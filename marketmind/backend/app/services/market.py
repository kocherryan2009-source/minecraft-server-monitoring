"""Derives quotes, returns and overview figures from daily bars.

Every number returned here is computed from bars that a provider delivered.
"""

import logging
from datetime import date, timedelta
from statistics import fmean

import pandas as pd

from app.errors import AppError
from app.providers.base import AssetClass, BarSeries, Instrument
from app.providers.registry import ProviderRegistry
from app.schemas import (
    AssetDetail,
    AssetSummary,
    Bar,
    BarsOut,
    ChartRange,
    ClassPerformance,
    MarketOverview,
    PeriodReturn,
    ProvenanceOut,
    SourceOption,
)

logger = logging.getLogger(__name__)

RANGE_OFFSETS = {
    ChartRange.ONE_MONTH: pd.DateOffset(months=1),
    ChartRange.THREE_MONTHS: pd.DateOffset(months=3),
    ChartRange.SIX_MONTHS: pd.DateOffset(months=6),
    ChartRange.ONE_YEAR: pd.DateOffset(years=1),
}
PERFORMANCE_PERIODS = {
    "1W": pd.DateOffset(weeks=1),
    "1M": pd.DateOffset(months=1),
    "3M": pd.DateOffset(months=3),
    "6M": pd.DateOffset(months=6),
    "1Y": pd.DateOffset(years=1),
}
# A real source is preferred over demo data as soon as it contains assets.
SOURCE_PREFERENCE = ["alphavantage", "csv", "demo"]
SPARKLINE_POINTS = 30
# Averages only combine assets whose latest prices are from the same week.
MAX_AGE_IN_AGGREGATES = timedelta(days=7)


def pct_change(current: float, reference: float) -> float:
    return (current / reference - 1) * 100


def return_since(frame: pd.DataFrame, start: pd.Timestamp) -> float | None:
    """Return from the last close on or before `start`; None if history is shorter."""
    before = frame["close"].loc[:start]
    if before.empty:
        return None
    return pct_change(frame["close"].iloc[-1], before.iloc[-1])


def _optional(value: float) -> float | None:
    return None if pd.isna(value) else float(value)


def summarize(instrument: Instrument, series: BarSeries, watched: bool) -> AssetSummary:
    close = series.frame["close"]
    last = float(close.iloc[-1])
    previous = float(close.iloc[-2]) if len(close) > 1 else last
    return AssetSummary(
        id=instrument.id,
        symbol=instrument.symbol,
        name=instrument.name,
        asset_class=instrument.asset_class,
        currency=instrument.currency,
        last=last,
        change=last - previous,
        change_pct=pct_change(last, previous),
        change_1m_pct=return_since(series.frame, close.index[-1] - pd.DateOffset(months=1)),
        volume=_optional(series.frame["volume"].iloc[-1]),
        sparkline=close.iloc[-SPARKLINE_POINTS:].tolist(),
        in_watchlist=watched,
        provenance=ProvenanceOut.model_validate(series.provenance),
    )


class MarketService:
    def __init__(self, registry: ProviderRegistry):
        self._registry = registry

    def list_assets(self, watched: set[str], source: str | None = None) -> list[AssetSummary]:
        providers = [self._registry.get(source)] if source else self._registry.all()
        summaries = []
        for provider in providers:
            for instrument in provider.list_instruments():
                try:
                    series = provider.get_bars(instrument.symbol, allow_fetch=False)
                except AppError as error:
                    # One broken asset must not take the whole list down.
                    logger.warning("Skipping %s: %s", instrument.id, error.message)
                    continue
                summaries.append(summarize(instrument, series, instrument.id in watched))
        return summaries

    def detail(self, asset_id: str, watched: set[str]) -> AssetDetail:
        provider, instrument = self._registry.resolve(asset_id)
        series = provider.get_bars(instrument.symbol)
        frame = series.frame
        latest_day = frame.index[-1]
        last = frame.iloc[-1]
        summary = summarize(instrument, series, instrument.id in watched)
        year = frame.loc[frame.index > latest_day - pd.DateOffset(years=1)]
        performance = [
            PeriodReturn(label=label, change_pct=return_since(frame, latest_day - offset))
            for label, offset in PERFORMANCE_PERIODS.items()
        ]
        year_end = pd.Timestamp(latest_day.year - 1, 12, 31)
        performance.insert(4, PeriodReturn(label="YTD", change_pct=return_since(frame, year_end)))
        return AssetDetail(
            **summary.model_dump(),
            open=last["open"],
            high=last["high"],
            low=last["low"],
            previous_close=summary.last - summary.change,
            high_52w=year["high"].max(),
            low_52w=year["low"].min(),
            average_volume_30d=_optional(frame["volume"].iloc[-30:].mean()),
            first_date=frame.index[0].date(),
            bar_count=len(frame),
            performance=performance,
        )

    def bars(self, asset_id: str, chart_range: ChartRange) -> BarsOut:
        provider, instrument = self._registry.resolve(asset_id)
        series = provider.get_bars(instrument.symbol)
        frame = series.frame
        if chart_range in RANGE_OFFSETS:
            frame = frame.loc[frame.index > frame.index[-1] - RANGE_OFFSETS[chart_range]]
        return BarsOut(
            asset_id=instrument.id,
            range=chart_range,
            bars=[
                Bar(
                    date=row.Index.date(),
                    open=row.open,
                    high=row.high,
                    low=row.low,
                    close=row.close,
                    volume=_optional(row.volume),
                )
                for row in frame.itertuples()
            ],
            provenance=ProvenanceOut.model_validate(series.provenance),
        )

    def overview(self, watched: set[str], source: str | None) -> MarketOverview:
        """Summarize one source. Synthetic and real prices are never averaged together."""
        options = [
            SourceOption(
                id=provider.id,
                label=provider.label,
                quality=provider.quality,
                asset_count=len(provider.list_instruments()),
            )
            for provider in self._registry.all()
        ]
        if source is None:
            available = {option.id for option in options if option.asset_count}
            source = next((s for s in SOURCE_PREFERENCE if s in available), options[0].id)

        assets = self.list_assets(watched, source)
        as_of: date | None = max((a.provenance.as_of for a in assets), default=None)
        current = [a for a in assets if as_of - a.provenance.as_of <= MAX_AGE_IN_AGGREGATES]
        classes = []
        for asset_class in AssetClass:
            members = [a for a in current if a.asset_class is asset_class]
            if not members:
                continue
            monthly = [a.change_1m_pct for a in members if a.change_1m_pct is not None]
            classes.append(
                ClassPerformance(
                    asset_class=asset_class,
                    count=len(members),
                    change_pct=fmean(a.change_pct for a in members),
                    change_1m_pct=fmean(monthly) if monthly else None,
                )
            )
        advancers = sum(a.change > 0 for a in current)
        decliners = sum(a.change < 0 for a in current)
        return MarketOverview(
            source=source,
            sources=options,
            as_of=as_of,
            advancers=advancers,
            decliners=decliners,
            unchanged=len(current) - advancers - decliners,
            outdated=len(assets) - len(current),
            classes=classes,
            assets=assets,
        )
