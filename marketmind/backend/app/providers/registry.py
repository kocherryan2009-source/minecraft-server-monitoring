"""Looks up providers by id. A new data source is added here and nowhere else."""

from app.errors import NotFoundError
from app.providers.base import Instrument, MarketDataProvider, is_valid_symbol


class ProviderRegistry:
    def __init__(self, providers: list[MarketDataProvider]):
        self._providers = {provider.id: provider for provider in providers}

    def all(self) -> list[MarketDataProvider]:
        return list(self._providers.values())

    def get(self, source: str) -> MarketDataProvider:
        try:
            return self._providers[source]
        except KeyError:
            raise NotFoundError("Unknown data source.") from None

    def resolve(self, asset_id: str) -> tuple[MarketDataProvider, Instrument]:
        """Turn an asset id such as 'demo:HLIX' into its provider and instrument."""
        source, _, symbol = asset_id.partition(":")
        if not is_valid_symbol(symbol):
            raise NotFoundError("Unknown asset.")
        provider = self.get(source)
        return provider, provider.get_instrument(symbol)
