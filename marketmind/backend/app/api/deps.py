"""Objects shared by the route handlers. They are created once in app.main."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

from app.config import Settings
from app.providers.alpha_vantage import AlphaVantageProvider
from app.providers.csv_import import CsvProvider
from app.providers.registry import ProviderRegistry
from app.services.market import MarketService
from app.services.watchlist import WatchlistService


@dataclass(frozen=True)
class Services:
    settings: Settings
    registry: ProviderRegistry
    market: MarketService
    watchlist: WatchlistService
    csv: CsvProvider
    alpha_vantage: AlphaVantageProvider


def get_services(request: Request) -> Services:
    return request.app.state.services


ServicesDep = Annotated[Services, Depends(get_services)]
