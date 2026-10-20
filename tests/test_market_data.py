import numpy as np
import pandas as pd
import pytest

from tests.conftest import FakeClient, make_master_prices
from tradingsys.forecasting.market_data import VOL_SPAN, MarketData
from tradingsys.models.data_process_model import DataProcessModel
from tradingsys.models.period_model import PeriodModel

DP_OFF = DataProcessModel(
    drop_ipo_tickers=False,
    drop_all_nan_tickers=False,
    keep_close_greater_than_10=False,
    keep_average_42d_volume_greater_than_1_million=False,
)


def build(master, tickers=("AAA", "BBB", "CCC"), dp=DP_OFF):
    period = PeriodModel(t0="2010-01-04", tf="2010-12-31")
    return MarketData(FakeClient(master), list(tickers), period, dp)


@pytest.fixture(autouse=True)
def _patch_fetch(monkeypatch):
    from tradingsys.forecasting import market_data as md
    monkeypatch.setattr(md, "fetch_price_history_cached",
                        lambda c, t, p: c.fetch_price_history(t, p.t0, p.tf))


def test_price_fields_are_exposed_per_ticker():
    md = build(make_master_prices())
    for attr in ("open_data", "high_data", "low_data", "close_data", "volume_data"):
        df = md.get(attr)
        assert list(df.columns) == ["AAA", "BBB", "CCC"]
    assert (md.high_data >= md.low_data).all().all()


def test_log_returns_match_manual_calculation():
    md = build(make_master_prices())
    expected = np.log(md.close_data / md.close_data.shift(1))
    pd.testing.assert_frame_equal(md.log_returns_close_data, expected)


def test_volatility_needs_full_span_before_first_value():
    md = build(make_master_prices())
    vol = md.volatility_data
    # first return is NaN, so first vol is at row VOL_SPAN
    assert vol.iloc[:VOL_SPAN].isna().all().all()
    assert vol.iloc[VOL_SPAN].notna().all()
    assert (vol.dropna() > 0).all().all()


def test_zero_volatility_is_nan_not_zero_or_inf():
    master = make_master_prices()
    master[("BBB", "Close")] = 42.0
    vol = build(master).volatility_data
    assert vol["BBB"].isna().all()
    assert not np.isinf(vol.to_numpy()).any()
    assert vol["AAA"].notna().any()


def test_get_rejects_unknown_and_non_data_attributes():
    md = build(make_master_prices())
    with pytest.raises(AttributeError):
        md.get("not_a_thing")
    with pytest.raises(AttributeError):
        md.get("get")            # a method, not a cached data property


def test_all_nan_ticker_dropped_only_when_step_enabled():
    master = make_master_prices()
    master[("CCC", "Close")] = np.nan
    on = DP_OFF.model_copy(update={"drop_all_nan_tickers": True})
    assert "CCC" not in build(master, dp=on).close_data.columns
    assert "CCC" in build(master, dp=DP_OFF).close_data.columns
