"""Shared fixtures.

Point-in-time idea
------------------
Run the system twice: once on all the data, and once on data that stops early
(the "cut"). Every value dated on or before the cut date must be identical in
both runs. If it isn't, that value was using information from its own future.
"""
import dataclasses

import pandas as pd
import pytest
from tradingsys import TradingSystemEnvironment

CUT_POINTS = [0.25, 0.50, 0.75]  # where to cut, as a fraction of the trading period


@pytest.fixture(scope="session")
def env() -> TradingSystemEnvironment:
    """The real environment, loaded from tradingsysenv.json, using all the data."""
    return TradingSystemEnvironment.load()


@pytest.fixture(params=CUT_POINTS, ids=lambda p: f"cut@{p:.0%}")
def cut_env(env, request) -> TradingSystemEnvironment:
    """Same environment, but its market data stops at the cut date."""
    prices = env.market.ohlcv_data
    dates = env.period.during(prices).index
    cut_date = dates[int(len(dates) * request.param)]

    # It's not obvious here but A cached_property stores its result in the instance's __dict__. 
    # It isn't a dataclass field, so dataclasses.replace doesn't copy it. 
    # replace calls __init__ again with only the six fields (period, universe, signals, and so on).
    cut = dataclasses.replace(env)                 # fresh copy, nothing computed yet
    cut.market.ohlcv_data = prices.loc[:cut_date]  # pre-fill the cache so the future is never seen
    return cut


@pytest.fixture
def assert_point_in_time():
    def check(full: pd.DataFrame, cut: pd.DataFrame):
        """`cut` was computed from data that stops early. Its rows must match the same rows of `full`."""
        expected = full.loc[:cut.index[-1]]
        assert len(cut) < len(full), "The cut run is not shorter, so the future was never hidden"
        assert expected.iloc[-1].notna().any(), "Cut date is inside the warm-up, nothing real to compare"
        pd.testing.assert_frame_equal(cut, expected)

    return check
