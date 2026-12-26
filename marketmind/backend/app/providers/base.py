"""The contract every market data source implements."""

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum

import numpy as np
import pandas as pd

from app.errors import DataValidationError

SYMBOL_PATTERN = r"^[A-Z0-9^][A-Z0-9^.=\-]{0,19}$"
PRICE_COLUMNS = ["open", "high", "low", "close"]
BAR_COLUMNS = [*PRICE_COLUMNS, "volume"]


class AssetClass(StrEnum):
    STOCK = "stock"
    ETF = "etf"
    CRYPTO = "crypto"
    COMMODITY = "commodity"
    FOREX = "forex"
    INDEX = "index"


class DataQuality(StrEnum):
    SYNTHETIC = "synthetic"  # generated, not a market price
    HISTORICAL = "historical"  # a fixed past dataset that does not update
    DELAYED = "delayed"  # real data that updates, but not in real time
    LIVE = "live"  # reserved: no Phase 1 provider delivers live data


class PriceAdjustment(StrEnum):
    """Whether prices account for splits and dividends."""

    NOT_APPLICABLE = "not_applicable"
    ADJUSTED = "adjusted"
    UNADJUSTED = "unadjusted"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Instrument:
    source: str
    symbol: str
    name: str
    asset_class: AssetClass
    currency: str

    @property
    def id(self) -> str:
        return f"{self.source}:{self.symbol}"


@dataclass(frozen=True)
class Provenance:
    source: str
    source_label: str
    quality: DataQuality
    adjustment: PriceAdjustment
    as_of: date
    retrieved_at: datetime | None = None
    is_stale: bool = False
    notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class BarSeries:
    """Daily bars: a DataFrame indexed by date with BAR_COLUMNS, oldest first."""

    frame: pd.DataFrame
    provenance: Provenance


@dataclass(frozen=True)
class ProviderStatus:
    id: str
    label: str
    quality: DataQuality
    configured: bool
    description: str
    requests_used: int | None = None
    requests_limit: int | None = None


class MarketDataProvider(ABC):
    id: str
    label: str
    quality: DataQuality

    @abstractmethod
    def status(self) -> ProviderStatus: ...

    @abstractmethod
    def list_instruments(self) -> list[Instrument]: ...

    @abstractmethod
    def get_instrument(self, symbol: str) -> Instrument:
        """Raise NotFoundError when the symbol is unknown."""

    @abstractmethod
    def get_bars(self, symbol: str, *, allow_fetch: bool = True) -> BarSeries:
        """Return all available daily bars.

        With allow_fetch=False the provider must answer from local data only, so
        that list views never spend an external request quota.
        """


def is_valid_symbol(symbol: str) -> bool:
    return re.fullmatch(SYMBOL_PATTERN, symbol) is not None


def find_bar_problems(frame: pd.DataFrame) -> pd.Series:
    """Describe the first problem of each invalid row; valid rows are absent."""
    prices = frame[PRICE_COLUMNS]
    volume = frame["volume"]
    checks = [
        (prices.isna().any(axis=1), "missing price"),
        (~np.isfinite(prices.fillna(1)).all(axis=1), "price is not a finite number"),
        ((prices <= 0).any(axis=1), "price must be greater than zero"),
        (frame["high"] < prices.max(axis=1), "high is below another price of the day"),
        (frame["low"] > prices.min(axis=1), "low is above another price of the day"),
        (volume.notna() & ((volume < 0) | np.isinf(volume)), "invalid volume"),
        (frame.index.duplicated(keep="first"), "duplicate date"),
    ]
    problems = pd.Series([None] * len(frame), index=range(len(frame)), dtype=object)
    for mask, message in checks:
        hits = np.asarray(mask, dtype=bool) & problems.isna().to_numpy()
        problems[hits] = message
    return problems.dropna()


def validate_bars(frame: pd.DataFrame) -> pd.DataFrame:
    """Return the bars sorted by date, or raise if any bar is implausible."""
    if frame.empty:
        raise DataValidationError("The data source returned no price data.")
    problems = find_bar_problems(frame)
    if not problems.empty:
        row = problems.index[0]
        raise DataValidationError(
            f"The data source returned an invalid bar for {frame.index[row]:%Y-%m-%d}: "
            f"{problems.iloc[0]}."
        )
    return frame[BAR_COLUMNS].sort_index()
