"""Synthetic data for fictional instruments, so the app works without any account.

Series are generated forward from a fixed start date with a fixed seed. A given day
therefore always has the same bar; only new days are appended as time passes.
"""

import zlib
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from functools import lru_cache

import numpy as np
import pandas as pd

from app.errors import NotFoundError
from app.providers.base import (
    AssetClass,
    BarSeries,
    DataQuality,
    Instrument,
    MarketDataProvider,
    PriceAdjustment,
    Provenance,
    ProviderStatus,
    validate_bars,
)

START = date(2023, 1, 2)
MARKET_SEED = 20230102


@dataclass(frozen=True)
class DemoSpec:
    symbol: str
    name: str
    asset_class: AssetClass
    currency: str
    start_price: float
    drift: float  # annual
    volatility: float  # annual
    beta: float  # exposure to the shared market factor
    volume: float | None  # typical daily volume; None where volume is not meaningful


S, E, C, M, F, X = (
    AssetClass.STOCK,
    AssetClass.ETF,
    AssetClass.CRYPTO,
    AssetClass.COMMODITY,
    AssetClass.FOREX,
    AssetClass.INDEX,
)

SPECS = [
    DemoSpec("DX500", "Demo Large Cap 500", X, "USD", 3850, 0.10, 0.03, 1.0, None),
    DemoSpec("DXTEC", "Demo Technology 100", X, "USD", 11200, 0.15, 0.07, 1.25, None),
    DemoSpec("DXEUR", "Demo Europe 50", X, "EUR", 3900, 0.07, 0.07, 0.8, None),
    DemoSpec("HLIX", "Helix Semiconductors", S, "USD", 148, 0.32, 0.36, 1.6, 41e6),
    DemoSpec("NRTH", "Northlight Software", S, "USD", 242, 0.18, 0.20, 1.2, 22e6),
    DemoSpec("ORBT", "Orbital Commerce", S, "USD", 86, 0.14, 0.27, 1.3, 38e6),
    DemoSpec("CDRA", "Cedra Health", S, "USD", 172, 0.04, 0.16, 0.5, 7.4e6),
    DemoSpec("GRNT", "Granite Industrial", S, "USD", 118, 0.08, 0.18, 0.9, 5.1e6),
    DemoSpec("VLTA", "Voltaic Motors", S, "USD", 124, -0.02, 0.48, 1.7, 88e6),
    DemoSpec("ALPN", "Alpenbank Group", S, "CHF", 58, 0.06, 0.19, 0.9, 6.2e6),
    DemoSpec("MRDN", "Meridian Energy", S, "USD", 97, 0.03, 0.22, 0.6, 14e6),
    DemoSpec("DWLD", "Demo World Equity ETF", E, "USD", 88, 0.09, 0.03, 0.9, 4.8e6),
    DemoSpec("DBND", "Demo Global Bond ETF", E, "USD", 74, 0.01, 0.055, 0.05, 6.6e6),
    DemoSpec("DDIV", "Demo Dividend ETF", E, "USD", 61, 0.06, 0.05, 0.7, 2.1e6),
    DemoSpec("BTX", "Bitrex Coin", C, "USD", 16600, 0.55, 0.50, 1.1, 24e3),
    DemoSpec("ETX", "Etherion", C, "USD", 1210, 0.35, 0.60, 1.3, 310e3),
    DemoSpec("SLX", "Solaris Network", C, "USD", 10.4, 0.60, 0.85, 1.5, 9.2e6),
    DemoSpec("GLDX", "Demo Gold Spot", M, "USD", 1825, 0.14, 0.14, 0.05, 185e3),
    DemoSpec("OILX", "Demo Crude Oil", M, "USD", 79, -0.03, 0.31, 0.4, 340e3),
    DemoSpec("CPRX", "Demo Copper", M, "USD", 3.8, 0.05, 0.21, 0.5, 72e3),
    DemoSpec("EURUSD-D", "Euro / US Dollar (demo)", F, "USD", 1.066, 0.01, 0.07, 0.1, None),
    DemoSpec("USDCHF-D", "US Dollar / Swiss Franc (demo)", F, "CHF", 0.924, -0.03, 0.07, 0.0, None),
    DemoSpec("GBPUSD-D", "British Pound / US Dollar (demo)", F, "USD", 1.21, 0.02, 0.08, 0.1, None),
]
SPECS_BY_SYMBOL = {spec.symbol: spec for spec in SPECS}


def last_completed_day(now: datetime) -> date:
    return now.astimezone(UTC).date() - timedelta(days=1)


def _stream(seed: int, name: str) -> np.random.Generator:
    return np.random.default_rng([seed, zlib.crc32(name.encode())])


@lru_cache(maxsize=64)
def generate_bars(symbol: str, end: date) -> pd.DataFrame:
    spec = SPECS_BY_SYMBOL[symbol]
    calendar = pd.date_range(START, end, freq="D")
    n = len(calendar)
    seed = zlib.crc32(symbol.encode())

    # One draw per calendar day keeps markets aligned with each other. Weekend draws
    # are dropped for markets that close, so trading days are what the volatility refers to.
    market = _stream(MARKET_SEED, "market").standard_normal(n)
    own = _stream(seed, "returns").standard_t(5, n) / np.sqrt(5 / 3)
    gap = _stream(seed, "gap").standard_normal(n)
    upper = np.abs(_stream(seed, "upper").standard_normal(n))
    lower = np.abs(_stream(seed, "lower").standard_normal(n))
    volume_noise = _stream(seed, "volume").standard_normal(n)

    trades_daily = spec.asset_class is AssetClass.CRYPTO
    open_days = np.ones(n, dtype=bool) if trades_daily else np.asarray(calendar.day_of_week < 5)
    days_per_year = 365 if trades_daily else 252

    # Slow volatility cycles make quiet and nervous periods visible.
    phase = seed % 360
    regime = 1 + 0.35 * np.sin(2 * np.pi * (np.arange(n) + phase) / 170)
    own_sigma = spec.volatility / np.sqrt(days_per_year)
    market_sigma = 0.14 / np.sqrt(days_per_year)
    sigma = np.hypot(own_sigma, spec.beta * market_sigma)
    returns = (
        spec.drift / days_per_year
        - sigma**2 / 2
        + regime * (own_sigma * own + spec.beta * market_sigma * market)
    )[open_days]

    close = spec.start_price * np.exp(np.cumsum(returns))
    previous = np.concatenate([[spec.start_price], close[:-1]])
    open_ = previous * np.exp(0.25 * sigma * gap[open_days])
    high = np.maximum(open_, close) * np.exp(0.45 * sigma * upper[open_days])
    low = np.minimum(open_, close) * np.exp(-0.45 * sigma * lower[open_days])
    if spec.volume is None:
        volume = np.full(len(close), np.nan)
    else:
        surprise = np.abs(returns) / sigma
        volume = np.round(
            spec.volume * np.exp(0.22 * volume_noise[open_days] + 0.25 * (surprise - 0.8))
        )

    decimals = 5 if spec.asset_class is AssetClass.FOREX else 4 if spec.start_price < 20 else 2
    frame = pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close},
        index=calendar[open_days],
    ).round(decimals)
    frame["volume"] = volume
    return validate_bars(frame)


class DemoProvider(MarketDataProvider):
    id = "demo"
    label = "Demo data"
    quality = DataQuality.SYNTHETIC

    def __init__(self, clock: Callable[[], datetime] = lambda: datetime.now(UTC)):
        self._clock = clock

    def status(self) -> ProviderStatus:
        return ProviderStatus(
            id=self.id,
            label=self.label,
            quality=self.quality,
            configured=True,
            description="Computer-generated prices for fictional instruments. Works offline.",
        )

    def list_instruments(self) -> list[Instrument]:
        return [self._instrument(spec) for spec in SPECS]

    def get_instrument(self, symbol: str) -> Instrument:
        return self._instrument(self._spec(symbol))

    def get_bars(self, symbol: str, *, allow_fetch: bool = True) -> BarSeries:
        self._spec(symbol)
        frame = generate_bars(symbol, last_completed_day(self._clock()))
        return BarSeries(
            frame=frame,
            provenance=Provenance(
                source=self.id,
                source_label=self.label,
                quality=self.quality,
                adjustment=PriceAdjustment.NOT_APPLICABLE,
                as_of=frame.index[-1].date(),
                notes=["Synthetic prices for a fictional instrument. Not market data."],
            ),
        )

    @staticmethod
    def _spec(symbol: str) -> DemoSpec:
        try:
            return SPECS_BY_SYMBOL[symbol]
        except KeyError:
            raise NotFoundError(f"There is no demo asset called {symbol}.") from None

    def _instrument(self, spec: DemoSpec) -> Instrument:
        return Instrument(self.id, spec.symbol, spec.name, spec.asset_class, spec.currency)
