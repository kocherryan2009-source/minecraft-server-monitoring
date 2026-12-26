"""Request and response bodies of the HTTP API."""

from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.providers.base import SYMBOL_PATTERN, AssetClass, DataQuality, PriceAdjustment


class ApiModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ChartRange(StrEnum):
    ONE_MONTH = "1M"
    THREE_MONTHS = "3M"
    SIX_MONTHS = "6M"
    ONE_YEAR = "1Y"
    ALL = "ALL"


class ProvenanceOut(ApiModel):
    source: str
    source_label: str
    quality: DataQuality
    adjustment: PriceAdjustment
    as_of: date
    retrieved_at: datetime | None
    is_stale: bool
    notes: list[str]


class AssetSummary(ApiModel):
    id: str
    symbol: str
    name: str
    asset_class: AssetClass
    currency: str
    last: float
    change: float
    change_pct: float
    change_1m_pct: float | None
    volume: float | None
    sparkline: list[float]
    in_watchlist: bool
    provenance: ProvenanceOut


class PeriodReturn(ApiModel):
    label: str
    change_pct: float | None = Field(description="None when the history is too short")


class AssetDetail(AssetSummary):
    open: float
    high: float
    low: float
    previous_close: float
    high_52w: float
    low_52w: float
    average_volume_30d: float | None
    first_date: date
    bar_count: int
    performance: list[PeriodReturn]


class Bar(ApiModel):
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: float | None


class BarsOut(ApiModel):
    asset_id: str
    range: ChartRange
    bars: list[Bar]
    provenance: ProvenanceOut


class ClassPerformance(ApiModel):
    asset_class: AssetClass
    count: int
    change_pct: float
    change_1m_pct: float | None


class SourceOption(ApiModel):
    id: str
    label: str
    quality: DataQuality
    asset_count: int


class MarketOverview(ApiModel):
    source: str
    sources: list[SourceOption]
    as_of: date | None
    advancers: int
    decliners: int
    unchanged: int
    outdated: int = Field(description="Assets left out of the aggregates because they are too old")
    classes: list[ClassPerformance]
    assets: list[AssetSummary]


class WatchlistAdd(BaseModel):
    asset_id: str = Field(min_length=3, max_length=48)


class DatasetOut(ApiModel):
    symbol: str
    name: str
    asset_class: AssetClass
    currency: str
    filename: str
    adjusted: bool
    imported_at: datetime


class ImportResult(ApiModel):
    asset_id: str
    rows: int
    skipped_rows: int
    first_date: date
    last_date: date
    adjusted: bool


class InstrumentOut(ApiModel):
    symbol: str = Field(pattern=SYMBOL_PATTERN)
    name: str = Field(min_length=1, max_length=120)
    asset_class: AssetClass
    currency: str = Field(pattern=r"^[A-Z]{3}$")


class ProviderStatusOut(ApiModel):
    id: str
    label: str
    quality: DataQuality
    configured: bool
    description: str
    requests_used: int | None
    requests_limit: int | None


class SystemStatus(ApiModel):
    version: str
    database: str
    providers: list[ProviderStatusOut]
