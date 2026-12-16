"""Market: vendor prices (OHLCV), plus the returns and volatility computed from them."""
import pandas as pd
import pytest

DERIVED = ["log_return", "simple_return", "volatility"]

# Features that peek at the future. They prove the point-in-time check can fail.
LEAKY = {
    "tomorrows_close": lambda market: market.close.shift(-1),
    "full_sample_zscore": lambda market: (market.close - market.close.mean()) / market.close.std(),
}


def test_ohlcv_data_has_no_nans_in_period(env):
    df = env.period.during(env.market.ohlcv_data)
    assert df.notna().all().all(), "Market data has missing values"


def test_dates_are_sorted_unique_and_not_in_the_future(env):
    dates = env.market.ohlcv_data.index
    assert dates.is_monotonic_increasing, "Dates are not sorted"
    assert dates.is_unique, "Duplicate dates"
    assert dates.max() <= pd.Timestamp.now(tz=dates.tz), "Data contains future dates"


@pytest.mark.parametrize("name", DERIVED)
def test_derived_data_is_point_in_time(env, cut_env, assert_point_in_time, name):
    assert_point_in_time(
        full=getattr(env.market, name),
        cut=getattr(cut_env.market, name),
    )


@pytest.mark.parametrize("name", LEAKY)
def test_point_in_time_check_catches_lookahead(env, cut_env, assert_point_in_time, name):
    leaky = LEAKY[name]
    with pytest.raises(AssertionError, match="are different"):  # pandas' message when frames differ
        assert_point_in_time(full=leaky(env.market), cut=leaky(cut_env.market))
