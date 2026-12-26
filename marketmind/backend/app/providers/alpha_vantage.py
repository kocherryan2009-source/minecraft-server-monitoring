"""Optional Alpha Vantage integration for daily stock and ETF prices.

A free key allows 25 requests per day and returns the latest 100 unadjusted daily
bars. Responses are cached, the quota is counted locally, and expired cache entries
are served when the API cannot answer.
"""

import logging
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import httpx
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.errors import (
    AppError,
    ConflictError,
    NotFoundError,
    ProviderNotConfiguredError,
    ProviderUnavailableError,
    RateLimitedError,
)
from app.models import ProviderCache, ProviderUsage, TrackedAsset, WatchlistItem
from app.providers.base import (
    BAR_COLUMNS,
    AssetClass,
    BarSeries,
    DataQuality,
    Instrument,
    MarketDataProvider,
    PriceAdjustment,
    Provenance,
    ProviderStatus,
    is_valid_symbol,
    validate_bars,
)

logger = logging.getLogger(__name__)

API_URL = "https://www.alphavantage.co/query"
SERIES_KEY = "Time Series (Daily)"
SUPPORTED_TYPES = {"Equity": AssetClass.STOCK, "ETF": AssetClass.ETF}
# After the API reports a limit, wait before asking again.
COOLDOWN = timedelta(minutes=5)


class AlphaVantageProvider(MarketDataProvider):
    id = "alphavantage"
    label = "Alpha Vantage"
    quality = DataQuality.DELAYED

    def __init__(
        self,
        settings: Settings,
        sessions: sessionmaker[Session],
        client: httpx.Client | None = None,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ):
        self._settings = settings
        self._sessions = sessions
        self._client = client or httpx.Client(timeout=15)
        self._clock = clock
        # One request at a time: this enforces the minimum interval and stops two
        # page loads from spending the quota on the same symbol.
        self._lock = threading.Lock()
        self._last_request = 0.0

    @property
    def configured(self) -> bool:
        return self._settings.alpha_vantage_api_key is not None

    def close(self) -> None:
        self._client.close()

    def status(self) -> ProviderStatus:
        with self._sessions() as session:
            usage = session.get(ProviderUsage, (self.id, self._clock().date()))
        return ProviderStatus(
            id=self.id,
            label=self.label,
            quality=self.quality,
            configured=self.configured,
            description="End-of-day stock and ETF prices from the Alpha Vantage API.",
            requests_used=usage.requests if usage else 0,
            requests_limit=self._settings.alpha_vantage_daily_limit,
        )

    def list_instruments(self) -> list[Instrument]:
        with self._sessions() as session:
            rows = session.scalars(
                select(TrackedAsset)
                .where(TrackedAsset.provider == self.id)
                .order_by(TrackedAsset.symbol)
            )
            return [self._instrument(row) for row in rows]

    def get_instrument(self, symbol: str) -> Instrument:
        with self._sessions() as session:
            return self._instrument(self._tracked(session, symbol))

    def get_bars(self, symbol: str, *, allow_fetch: bool = True) -> BarSeries:
        self.get_instrument(symbol)
        return self._load_bars(symbol, allow_fetch=allow_fetch)

    def search(self, query: str) -> list[Instrument]:
        keywords = " ".join(query.lower().split())
        payload, _, _ = self._cached(
            f"{self.id}:search:{keywords}",
            {"function": "SYMBOL_SEARCH", "keywords": keywords},
            _parse_search,
        )
        return [Instrument(self.id, **row) for row in _with_asset_class(payload)]

    def track(self, instrument: Instrument) -> None:
        """Add an asset. Prices are loaded first, so an unknown symbol is never saved."""
        with self._sessions() as session:
            if self._find(session, instrument.symbol):
                raise ConflictError(f"{instrument.symbol} is already in your assets.")
        self._load_bars(instrument.symbol, allow_fetch=True)
        with self._sessions.begin() as session:
            if self._find(session, instrument.symbol):
                return
            session.add(
                TrackedAsset(
                    provider=self.id,
                    symbol=instrument.symbol,
                    name=instrument.name,
                    asset_class=instrument.asset_class.value,
                    currency=instrument.currency,
                )
            )

    def untrack(self, symbol: str) -> None:
        with self._sessions.begin() as session:
            asset = self._tracked(session, symbol)
            watched = session.get(WatchlistItem, self._instrument(asset).id)
            if watched:
                session.delete(watched)
            session.delete(asset)

    # --- bars -----------------------------------------------------------------

    def _load_bars(self, symbol: str, *, allow_fetch: bool) -> BarSeries:
        payload, fetched_at, warning = self._cached(
            f"{self.id}:daily:{symbol}",
            {"function": "TIME_SERIES_DAILY", "symbol": symbol, "outputsize": "compact"},
            _parse_daily,
            allow_fetch=allow_fetch,
        )
        frame = pd.DataFrame(payload, columns=["date", *BAR_COLUMNS]).set_index("date")
        frame.index = pd.DatetimeIndex(frame.index)
        notes = [
            "Raw prices without split or dividend adjustment. A free key covers the latest "
            "100 trading days."
        ]
        if warning:
            notes.insert(0, warning)
        return BarSeries(
            frame=frame,
            provenance=Provenance(
                source=self.id,
                source_label=self.label,
                quality=self.quality,
                adjustment=PriceAdjustment.UNADJUSTED,
                as_of=frame.index[-1].date(),
                retrieved_at=fetched_at,
                is_stale=self._is_expired(fetched_at),
                notes=notes,
            ),
        )

    # --- cache and requests ---------------------------------------------------

    def _cached(
        self,
        key: str,
        params: dict[str, str],
        parse: Callable[[dict], list],
        *,
        allow_fetch: bool = True,
    ) -> tuple[list, datetime, str | None]:
        """Return (payload, fetched_at, warning)."""
        cached = self._read_cache(key)
        if cached and (not allow_fetch or not self._is_expired(cached.fetched_at)):
            return cached.payload, cached.fetched_at, None
        if not allow_fetch:
            raise ProviderUnavailableError("No stored prices for this asset yet.")

        with self._lock:
            cached = self._read_cache(key)
            if cached and not self._is_expired(cached.fetched_at):
                return cached.payload, cached.fetched_at, None
            try:
                payload = parse(self._request(params))
            except AppError as error:
                if cached is None or isinstance(error, NotFoundError):
                    raise
                return (
                    cached.payload,
                    cached.fetched_at,
                    f"Showing stored prices. {error.message}",
                )
            now = self._clock()
            with self._sessions.begin() as session:
                session.merge(ProviderCache(key=key, payload=payload, fetched_at=now))
            return payload, now, None

    def _read_cache(self, key: str) -> ProviderCache | None:
        with self._sessions() as session:
            return session.get(ProviderCache, key)

    def _is_expired(self, fetched_at: datetime) -> bool:
        ttl = timedelta(hours=self._settings.alpha_vantage_cache_hours)
        return self._clock() - fetched_at >= ttl

    def _request(self, params: dict[str, str]) -> dict:
        """Send one request. Must be called with the lock held.

        The API key is part of the URL, so neither the URL nor an httpx exception
        text may reach a log or an error message.
        """
        key = self._settings.alpha_vantage_api_key
        if key is None:
            raise ProviderNotConfiguredError(
                "Alpha Vantage is not configured. Add ALPHA_VANTAGE_API_KEY to backend/.env "
                "and restart the backend."
            )
        self._reserve_quota()
        wait = self._last_request + self._settings.alpha_vantage_min_interval_seconds
        time.sleep(max(0.0, wait - time.monotonic()))
        self._last_request = time.monotonic()

        try:
            response = self._client.get(
                API_URL, params={**params, "apikey": key.get_secret_value()}
            )
            status = response.status_code
            data = response.json() if status == 200 else None
        except httpx.HTTPError as error:
            logger.warning("Alpha Vantage request failed: %s", type(error).__name__)
            raise ProviderUnavailableError("Alpha Vantage could not be reached.") from None
        except ValueError:
            raise ProviderUnavailableError("Alpha Vantage sent an unreadable response.") from None

        if status == 429:
            self._start_cooldown()
            raise RateLimitedError("Alpha Vantage is limiting requests. Try again later.")
        if not isinstance(data, dict):
            logger.warning("Alpha Vantage answered with HTTP %s", status)
            raise ProviderUnavailableError("Alpha Vantage returned an error.")
        if "Error Message" in data:
            raise NotFoundError("Alpha Vantage does not know this symbol.")
        # Limits, invalid keys and premium notices all arrive as HTTP 200 with a text.
        # The text can repeat the API key, so it is not passed on.
        if "Note" in data or "Information" in data:
            self._start_cooldown()
            raise RateLimitedError(
                "Alpha Vantage refused the request, usually because a request limit was "
                "reached. Try again later, and check your key if this continues."
            )
        return data

    def _reserve_quota(self) -> None:
        now = self._clock()
        with self._sessions.begin() as session:
            usage = session.get(ProviderUsage, (self.id, now.date()))
            if usage is None:
                usage = ProviderUsage(provider=self.id, day=now.date(), requests=0)
                session.add(usage)
            if usage.blocked_until and now.timestamp() < usage.blocked_until:
                raise RateLimitedError(
                    "Alpha Vantage recently refused a request. Try again in a few minutes."
                )
            if usage.requests >= self._settings.alpha_vantage_daily_limit:
                raise RateLimitedError(
                    "Today's Alpha Vantage request limit is used up. It resets at midnight UTC."
                )
            usage.requests += 1

    def _start_cooldown(self) -> None:
        now = self._clock()
        with self._sessions.begin() as session:
            usage = session.get(ProviderUsage, (self.id, now.date()))
            if usage:
                usage.blocked_until = int((now + COOLDOWN).timestamp())

    # --- tracked assets -------------------------------------------------------

    def _find(self, session: Session, symbol: str) -> TrackedAsset | None:
        return session.scalar(
            select(TrackedAsset).where(
                TrackedAsset.provider == self.id, TrackedAsset.symbol == symbol
            )
        )

    def _tracked(self, session: Session, symbol: str) -> TrackedAsset:
        asset = self._find(session, symbol)
        if asset is None:
            raise NotFoundError(f"{symbol} has not been added from Alpha Vantage.")
        return asset

    def _instrument(self, row: TrackedAsset) -> Instrument:
        return Instrument(self.id, row.symbol, row.name, AssetClass(row.asset_class), row.currency)


def _parse_daily(data: dict) -> list:
    series = data.get(SERIES_KEY)
    if not isinstance(series, dict) or not series:
        raise ProviderUnavailableError("Alpha Vantage returned no daily prices.")
    try:
        frame = pd.DataFrame(
            [
                [float(bar[f"{n}. {column}"]) for n, column in enumerate(BAR_COLUMNS, start=1)]
                for bar in series.values()
            ],
            columns=BAR_COLUMNS,
            index=pd.to_datetime(list(series), format="%Y-%m-%d"),
        )
    except (KeyError, TypeError, ValueError):
        raise ProviderUnavailableError("Alpha Vantage sent an unexpected format.") from None
    frame = validate_bars(frame)
    return [
        [f"{day:%Y-%m-%d}", *row]
        for day, row in zip(frame.index, frame.values.tolist(), strict=True)
    ]


def _parse_search(data: dict) -> list:
    matches = data.get("bestMatches")
    if not isinstance(matches, list):
        raise ProviderUnavailableError("Alpha Vantage sent an unexpected format.")
    results = []
    for match in matches:
        symbol = str(match.get("1. symbol", "")).upper()
        currency = str(match.get("8. currency", "")).upper()
        kind = SUPPORTED_TYPES.get(match.get("3. type"))
        if kind and is_valid_symbol(symbol) and len(currency) == 3 and currency.isalpha():
            results.append(
                {
                    "symbol": symbol,
                    "name": str(match.get("2. name") or symbol)[:120],
                    "asset_class": kind.value,
                    "currency": currency,
                }
            )
    return results


def _with_asset_class(rows: list[dict]) -> list[dict]:
    return [{**row, "asset_class": AssetClass(row["asset_class"])} for row in rows]
