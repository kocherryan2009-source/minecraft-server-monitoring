"""Database tables."""

from datetime import UTC, date, datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class UtcDateTime(TypeDecorator):
    """Timezone-aware UTC datetimes on every backend (SQLite drops the offset)."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_result_value(self, value, dialect):
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value


class WatchlistItem(Base):
    __tablename__ = "watchlist_items"

    asset_id: Mapped[str] = mapped_column(String(48), primary_key=True)
    added_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utcnow)


class CsvDataset(Base):
    __tablename__ = "csv_datasets"

    id: Mapped[int] = mapped_column(primary_key=True)
    symbol: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    asset_class: Mapped[str] = mapped_column(String(20))
    currency: Mapped[str] = mapped_column(String(3))
    filename: Mapped[str] = mapped_column(String(255))
    adjusted: Mapped[bool]
    imported_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utcnow)

    bars: Mapped[list["CsvBar"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan", passive_deletes=True
    )


class CsvBar(Base):
    __tablename__ = "csv_bars"

    dataset_id: Mapped[int] = mapped_column(
        ForeignKey("csv_datasets.id", ondelete="CASCADE"), primary_key=True
    )
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    open: Mapped[float] = mapped_column(Float)
    high: Mapped[float] = mapped_column(Float)
    low: Mapped[float] = mapped_column(Float)
    close: Mapped[float] = mapped_column(Float)
    volume: Mapped[float | None] = mapped_column(Float)

    dataset: Mapped[CsvDataset] = relationship(back_populates="bars")


class TrackedAsset(Base):
    """An asset the user added from an external provider."""

    __tablename__ = "tracked_assets"
    __table_args__ = (UniqueConstraint("provider", "symbol"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    provider: Mapped[str] = mapped_column(String(20))
    symbol: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(120))
    asset_class: Mapped[str] = mapped_column(String(20))
    currency: Mapped[str] = mapped_column(String(3))
    added_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utcnow)


class ProviderCache(Base):
    """Parsed provider responses. Expired rows are kept as a fallback for outages."""

    __tablename__ = "provider_cache"

    key: Mapped[str] = mapped_column(String(160), primary_key=True)
    payload: Mapped[dict | list] = mapped_column(JSON)
    fetched_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utcnow)


class ProviderUsage(Base):
    """Requests sent per provider and UTC day, so the quota survives restarts."""

    __tablename__ = "provider_usage"

    provider: Mapped[str] = mapped_column(String(20), primary_key=True)
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    requests: Mapped[int] = mapped_column(Integer, default=0)
    blocked_until: Mapped[int | None] = mapped_column(BigInteger)
