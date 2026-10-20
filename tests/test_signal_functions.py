import numpy as np
import pandas as pd
import pytest

from tradingsys import signal_functions as sf


def test_absolute_momentum_sums_lagged_log_returns():
    r = pd.DataFrame({"A": [0.01, 0.02, -0.01, 0.03, 0.04, 0.05, -0.02]})
    out = sf.absolute_momentum(lookback_days=3, skip_days=2)(r)
    # value at t = sum(r[t-skip-lookback+1 .. t-skip])
    assert out["A"].iloc[:4].isna().all()
    assert out["A"].iloc[4] == pytest.approx(0.01 + 0.02 - 0.01)
    assert out["A"].iloc[5] == pytest.approx(0.02 - 0.01 + 0.03)
    assert out["A"].iloc[6] == pytest.approx(-0.01 + 0.03 + 0.04)


def test_absolute_momentum_never_uses_current_or_skipped_returns():
    base = pd.Series(np.linspace(-0.01, 0.02, 30))
    spiked = base.copy()
    spiked.iloc[20] += 5.0
    f = sf.absolute_momentum(lookback_days=5, skip_days=3)
    diff = (f(spiked) - f(base)).abs().fillna(0)
    assert (diff.iloc[:23] == 0).all()   # return at t=20 is skipped until t=23
    assert (diff.iloc[23:28] > 0).all()  # and then sits in the window for 5 days


def test_absolute_momentum_works_on_series():
    out = sf.absolute_momentum(2, 0)(pd.Series([1.0, 2.0, 3.0]))
    assert out.tolist()[1:] == [3.0, 5.0]


def test_donchian_known_values():
    high = pd.DataFrame({"A": [10, 12, 11, 13]}, dtype=float)
    low = pd.DataFrame({"A": [8, 9, 7, 10]}, dtype=float)
    close = pd.DataFrame({"A": [9, 11, 8, 12]}, dtype=float)
    out = sf.donchain_breakout(2)(high_data=high, low_data=low, close_data=close)
    assert np.isnan(out["A"].iloc[0])
    # t=1: hi=12, lo=8, mid=10, width=4, close=11 -> 0.25
    assert out["A"].iloc[1] == pytest.approx(0.25)
    # t=2: hi=12, lo=7, mid=9.5, width=5, close=8 -> -0.3
    assert out["A"].iloc[2] == pytest.approx(-0.3)
    # t=3: hi=13, lo=7, mid=10, width=6, close=12 -> 1/3
    assert out["A"].iloc[3] == pytest.approx(1 / 3)


def test_donchian_bounded_by_half_when_close_inside_range():
    rng = np.random.default_rng(1)
    close = pd.Series(100 + rng.normal(0, 1, 200).cumsum())
    high, low = close + 0.5, close - 0.5
    out = sf.donchain_breakout(10)(high_data=high, low_data=low, close_data=close).dropna()
    assert out.between(-0.5, 0.5).all()


def test_donchian_flat_market_gives_nan_not_inf():
    flat = pd.DataFrame({"A": [5.0] * 10})
    out = sf.donchain_breakout(3)(high_data=flat, low_data=flat, close_data=flat)
    assert not np.isinf(out.to_numpy()).any()
    assert out["A"].isna().all()
