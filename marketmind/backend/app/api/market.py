from typing import Annotated

from fastapi import APIRouter, Path, Query, Response

from app.api.deps import ServicesDep
from app.schemas import (
    AssetDetail,
    AssetSummary,
    BarsOut,
    ChartRange,
    MarketOverview,
    WatchlistAdd,
)

router = APIRouter(prefix="/api", tags=["market"])

AssetId = Annotated[str, Path(max_length=48)]
Source = Annotated[str | None, Query(max_length=20)]


@router.get("/markets/overview")
def get_overview(services: ServicesDep, source: Source = None) -> MarketOverview:
    return services.market.overview(set(services.watchlist.ids()), source)


@router.get("/assets")
def list_assets(services: ServicesDep, source: Source = None) -> list[AssetSummary]:
    return services.market.list_assets(set(services.watchlist.ids()), source)


@router.get("/assets/{asset_id}")
def get_asset(services: ServicesDep, asset_id: AssetId) -> AssetDetail:
    return services.market.detail(asset_id, set(services.watchlist.ids()))


@router.get("/assets/{asset_id}/bars")
def get_bars(
    services: ServicesDep,
    asset_id: AssetId,
    chart_range: Annotated[ChartRange, Query(alias="range")] = ChartRange.SIX_MONTHS,
) -> BarsOut:
    return services.market.bars(asset_id, chart_range)


@router.get("/watchlist")
def get_watchlist(services: ServicesDep) -> list[AssetSummary]:
    ids = services.watchlist.ids()
    assets = {asset.id: asset for asset in services.market.list_assets(set(ids))}
    return [assets[asset_id] for asset_id in ids if asset_id in assets]


@router.post("/watchlist", status_code=204)
def add_to_watchlist(services: ServicesDep, body: WatchlistAdd) -> Response:
    _, instrument = services.registry.resolve(body.asset_id)
    services.watchlist.add(instrument.id)
    return Response(status_code=204)


@router.delete("/watchlist/{asset_id}", status_code=204)
def remove_from_watchlist(services: ServicesDep, asset_id: AssetId) -> Response:
    services.watchlist.remove(asset_id)
    return Response(status_code=204)
