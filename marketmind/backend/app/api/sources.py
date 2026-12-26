from pathlib import PurePath
from typing import Annotated

from fastapi import APIRouter, File, Form, Path, Query, Response, UploadFile

from app import __version__
from app.api.deps import ServicesDep
from app.errors import PayloadTooLargeError
from app.providers.base import SYMBOL_PATTERN, AssetClass, Instrument
from app.schemas import (
    DatasetOut,
    ImportResult,
    InstrumentOut,
    ProviderStatusOut,
    SystemStatus,
)
from app.services.csv_parser import parse_csv

router = APIRouter(prefix="/api", tags=["data sources"])

Symbol = Annotated[str, Path(pattern=SYMBOL_PATTERN)]


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/system/status")
def system_status(services: ServicesDep) -> SystemStatus:
    return SystemStatus(
        version=__version__,
        database=services.settings.database_url.partition(":")[0].partition("+")[0],
        providers=[
            ProviderStatusOut.model_validate(provider.status())
            for provider in services.registry.all()
        ],
    )


@router.get("/imports/csv")
def list_imports(services: ServicesDep) -> list[DatasetOut]:
    return [DatasetOut.model_validate(row) for row in services.csv.list_datasets()]


@router.post("/imports/csv", status_code=201)
def import_csv(
    services: ServicesDep,
    file: Annotated[UploadFile, File()],
    symbol: Annotated[str, Form(pattern=SYMBOL_PATTERN)],
    name: Annotated[str, Form(min_length=1, max_length=120)],
    asset_class: Annotated[AssetClass, Form()],
    currency: Annotated[str, Form(pattern=r"^[A-Z]{3}$")],
    replace: Annotated[bool, Form()] = False,
) -> ImportResult:
    limit = services.settings.max_csv_bytes
    content = file.file.read(limit + 1)
    if len(content) > limit:
        raise PayloadTooLargeError(f"The file is larger than {limit / 1024 / 1024:.0f} MB.")
    parsed = parse_csv(content, services.settings.max_csv_rows)
    instrument = Instrument(services.csv.id, symbol, name, asset_class, currency)
    filename = PurePath((file.filename or "upload.csv").replace("\\", "/")).name[:255]
    services.csv.save(instrument, filename, parsed, replace=replace)
    return ImportResult(
        asset_id=instrument.id,
        rows=len(parsed.frame),
        skipped_rows=parsed.skipped_rows,
        first_date=parsed.frame.index[0].date(),
        last_date=parsed.frame.index[-1].date(),
        adjusted=parsed.adjusted,
    )


@router.delete("/imports/csv/{symbol}", status_code=204)
def delete_import(services: ServicesDep, symbol: Symbol) -> Response:
    services.csv.delete(symbol)
    return Response(status_code=204)


@router.get("/alpha-vantage/search")
def search_alpha_vantage(
    services: ServicesDep, q: Annotated[str, Query(min_length=1, max_length=50)]
) -> list[InstrumentOut]:
    return [InstrumentOut.model_validate(row) for row in services.alpha_vantage.search(q)]


@router.get("/alpha-vantage/assets")
def list_alpha_vantage_assets(services: ServicesDep) -> list[InstrumentOut]:
    return [InstrumentOut.model_validate(row) for row in services.alpha_vantage.list_instruments()]


@router.post("/alpha-vantage/assets", status_code=204)
def add_alpha_vantage_asset(services: ServicesDep, body: InstrumentOut) -> Response:
    services.alpha_vantage.track(Instrument(services.alpha_vantage.id, **body.model_dump()))
    return Response(status_code=204)


@router.delete("/alpha-vantage/assets/{symbol}", status_code=204)
def remove_alpha_vantage_asset(services: ServicesDep, symbol: Symbol) -> Response:
    services.alpha_vantage.untrack(symbol)
    return Response(status_code=204)
