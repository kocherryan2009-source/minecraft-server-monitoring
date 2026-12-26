"""Historical data the user imported from CSV files."""

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.errors import ConflictError, NotFoundError
from app.models import CsvBar, CsvDataset, WatchlistItem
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
)
from app.services.csv_parser import ParsedCsv


class CsvProvider(MarketDataProvider):
    id = "csv"
    label = "CSV import"
    quality = DataQuality.HISTORICAL

    def __init__(self, sessions: sessionmaker[Session]):
        self._sessions = sessions

    def status(self) -> ProviderStatus:
        return ProviderStatus(
            id=self.id,
            label=self.label,
            quality=self.quality,
            configured=True,
            description="Daily price files you import. Stored locally, never auto-updated.",
        )

    def list_instruments(self) -> list[Instrument]:
        return [self._instrument(dataset) for dataset in self.list_datasets()]

    def get_instrument(self, symbol: str) -> Instrument:
        with self._sessions() as session:
            return self._instrument(self._dataset(session, symbol))

    def get_bars(self, symbol: str, *, allow_fetch: bool = True) -> BarSeries:
        with self._sessions() as session:
            dataset = self._dataset(session, symbol)
            rows = session.execute(
                select(
                    CsvBar.date, CsvBar.open, CsvBar.high, CsvBar.low, CsvBar.close, CsvBar.volume
                )
                .where(CsvBar.dataset_id == dataset.id)
                .order_by(CsvBar.date)
            ).all()
        frame = pd.DataFrame(rows, columns=["date", *BAR_COLUMNS]).set_index("date").astype(float)
        frame.index = pd.DatetimeIndex(frame.index)
        notes = [f"Imported from {dataset.filename}."]
        if not dataset.adjusted:
            notes.append(
                "The file has no complete Adj Close column. Splits or dividends may distort "
                "historical returns."
            )
        return BarSeries(
            frame=frame,
            provenance=Provenance(
                source=self.id,
                source_label=self.label,
                quality=self.quality,
                adjustment=(
                    PriceAdjustment.ADJUSTED if dataset.adjusted else PriceAdjustment.UNKNOWN
                ),
                as_of=frame.index[-1].date(),
                retrieved_at=dataset.imported_at,
                notes=notes,
            ),
        )

    def list_datasets(self) -> list[CsvDataset]:
        with self._sessions() as session:
            return list(session.scalars(select(CsvDataset).order_by(CsvDataset.symbol)))

    def save(
        self, instrument: Instrument, filename: str, parsed: ParsedCsv, *, replace: bool
    ) -> None:
        with self._sessions.begin() as session:
            existing = session.scalar(
                select(CsvDataset).where(CsvDataset.symbol == instrument.symbol)
            )
            if existing:
                if not replace:
                    raise ConflictError(
                        f"{instrument.symbol} was already imported. "
                        "Choose to replace it, or use another symbol."
                    )
                session.delete(existing)
                session.flush()
            dataset = CsvDataset(
                symbol=instrument.symbol,
                name=instrument.name,
                asset_class=instrument.asset_class.value,
                currency=instrument.currency,
                filename=filename,
                adjusted=parsed.adjusted,
            )
            session.add(dataset)
            session.flush()
            session.add_all(
                CsvBar(
                    dataset_id=dataset.id,
                    date=row.Index.date(),
                    open=row.open,
                    high=row.high,
                    low=row.low,
                    close=row.close,
                    volume=None if pd.isna(row.volume) else row.volume,
                )
                for row in parsed.frame.itertuples()
            )

    def delete(self, symbol: str) -> None:
        with self._sessions.begin() as session:
            dataset = self._dataset(session, symbol)
            watched = session.get(WatchlistItem, self._instrument(dataset).id)
            if watched:
                session.delete(watched)
            session.delete(dataset)

    @staticmethod
    def _dataset(session: Session, symbol: str) -> CsvDataset:
        dataset = session.scalar(select(CsvDataset).where(CsvDataset.symbol == symbol))
        if dataset is None:
            raise NotFoundError(f"There is no imported data for {symbol}.")
        return dataset

    def _instrument(self, dataset: CsvDataset) -> Instrument:
        return Instrument(
            self.id,
            dataset.symbol,
            dataset.name,
            AssetClass(dataset.asset_class),
            dataset.currency,
        )
