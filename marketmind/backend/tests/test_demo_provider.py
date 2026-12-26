from datetime import UTC, date, datetime

import pandas as pd
import pytest

from app.providers.base import AssetClass, DataQuality, find_bar_problems
from app.providers.demo import SPECS, DemoProvider, generate_bars


def test_past_bars_never_change_when_new_days_are_added():
    short = generate_bars("HLIX", date(2025, 3, 3))
    long = generate_bars("HLIX", date(2026, 3, 3))
    pd.testing.assert_frame_equal(short, long.iloc[: len(short)], check_freq=False)


@pytest.mark.parametrize("symbol", [spec.symbol for spec in SPECS])
def test_bars_are_plausible(symbol):
    frame = generate_bars(symbol, date(2026, 12, 1))
    assert find_bar_problems(frame).empty
    assert frame["close"].pct_change().abs().max() < 0.6


def test_only_crypto_trades_on_weekends():
    provider = DemoProvider(clock=lambda: datetime(2026, 6, 15, 8, tzinfo=UTC))  # a Monday
    as_of = {
        i.asset_class: provider.get_bars(i.symbol).provenance.as_of
        for i in provider.list_instruments()
    }
    assert as_of[AssetClass.CRYPTO] == date(2026, 6, 14)
    assert as_of[AssetClass.STOCK] == date(2026, 6, 12)


def test_every_series_is_labelled_synthetic():
    provider = DemoProvider()
    for instrument in provider.list_instruments():
        assert provider.get_bars(instrument.symbol).provenance.quality is DataQuality.SYNTHETIC
