"""End-to-end tests of ForecastGenerator.forecasts on synthetic data."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from pandas.tseries.holiday import USFederalHolidayCalendar
from pandas.tseries.offsets import CustomBusinessDay

from tests.conftest import FakeClient, MASTER_END, MASTER_START, T0, TF, TICKERS, make_env, make_master_prices
from tradingsys.forecasting import forecast_generator as fg
from tradingsys.forecasting.market_data import VOL_SPAN

MOM_ONLY = [
    {"name": "absolute_momentum",
     "function_args": {"skip_days": 5, "lookback_days": 10},
     "data_needs": ["log_returns_close_data"]},
]


# ---------------------------------------------------------------- shape / contract

def test_columns_are_signal_x_ticker(build_generator):
    gen, _ = build_generator()
    f = gen.forecasts
    assert f.columns.nlevels == 2
    assert set(f.columns.get_level_values(1)) == set(TICKERS)
    assert len(set(f.columns.get_level_values(0))) == 4  # 2 momentum + 2 donchian sweeps
    assert not f.columns.duplicated().any()


def test_index_is_exactly_requested_period(build_generator):
    gen, _ = build_generator()
    f = gen.forecasts
    assert f.index.min() == pd.Timestamp(T0)
    assert f.index.max() == pd.Timestamp(TF)
    assert f.index.is_monotonic_increasing and f.index.is_unique
    assert len(f) == len(pd.bdate_range(T0, TF))


def test_no_infinite_values_and_all_finite_after_warmup(build_generator):
    gen, _ = build_generator()
    f = gen.forecasts
    assert not np.isinf(f.to_numpy()).any()
    assert f.notna().all().all(), "forecasts at/after t0 should be fully populated for clean data"


def test_forecasts_are_clipped_to_limit(build_generator):
    gen, _ = build_generator()
    assert gen.forecasts.abs().max().max() <= fg.FORECAST_LIMIT


def test_clip_is_actually_applied(build_generator, monkeypatch):
    monkeypatch.setattr(fg, "FORECAST_LIMIT", 3)
    gen, _ = build_generator()
    f = gen.forecasts
    assert f.abs().max().max() == pytest.approx(3)
    assert (f.abs() >= 3 - 1e-12).any().any()


def test_typical_forecast_magnitude_near_target_of_10(build_generator):
    gen, _ = build_generator()
    mean_abs = gen.forecasts.abs().mean().mean()
    # scalar targets mean|f| = 10 (before clipping at 20, so slightly below)
    assert 6 < mean_abs <= 10.5, mean_abs


def test_forecasts_is_cached(build_generator):
    gen, client = build_generator()
    assert gen.forecasts is gen.forecasts
    assert len(client.calls) == 1


def test_deterministic_across_instances(build_generator):
    a, _ = build_generator()
    b, _ = build_generator()
    pd.testing.assert_frame_equal(a.forecasts, b.forecasts)


# ---------------------------------------------------------------- reference implementation

def _reference(close: pd.Series, skip, lookback, t0, tf):
    """Independent, loop-based calculation for the momentum signal on a single ticker."""
    c = close.to_numpy()
    n = len(c)
    r = np.full(n, np.nan)
    r[1:] = np.log(c[1:] / c[:-1])
    vol = pd.Series(r, index=close.index).ewm(span=VOL_SPAN, min_periods=VOL_SPAN).std().to_numpy()

    raw = np.full(n, np.nan)
    for t in range(n):
        lo, hi = t - skip - lookback + 1, t - skip
        if lo >= 0 and not np.isnan(r[lo:hi + 1]).any():
            raw[t] = r[lo:hi + 1].sum()
    f = raw / vol

    out = np.full(n, np.nan)
    seen = []
    for t in range(n):
        if not np.isnan(f[t]):
            seen.append(abs(f[t]))
        if len(seen) >= fg.AVG_ABS_MIN_PERIOD:
            avg = np.mean(seen)
            if avg > 0:
                out[t] = np.clip(f[t] * 10 / avg, -fg.FORECAST_LIMIT, fg.FORECAST_LIMIT)
    shifted = pd.Series(out, index=close.index).shift(1)  # hardcoded on purpose: spec is "trade on yesterday's info"
    return shifted.loc[t0:tf]


def test_matches_independent_reference_for_momentum(build_generator, master):
    gen, client = build_generator(make_env(signals=MOM_ONLY))
    f = gen.forecasts
    name = "ABSOLUTE_MOMENTUM_SKIP_DAYS_5_LOOKBACK_DAYS_10"
    padded = gen.padded_period
    for t in TICKERS:
        close = master[(t, "Close")].loc[pd.Timestamp(padded.t0):pd.Timestamp(padded.tf)]
        expected = _reference(close, 5, 10, T0, TF)
        pd.testing.assert_series_equal(f[(name, t)], expected, check_names=False, rtol=1e-9, atol=1e-9)


# ---------------------------------------------------------------- no lookahead

def test_no_lookahead_truncating_the_future_changes_nothing(build_generator, master):
    full, _ = build_generator(make_env(tf="2012-12-31"))
    cut, _ = build_generator(make_env(tf="2012-09-28"))
    overlap = cut.forecasts.index
    pd.testing.assert_frame_equal(full.forecasts.loc[overlap], cut.forecasts)


def test_forecast_on_day_d_only_depends_on_data_before_d(build_generator, master):
    base, _ = build_generator()
    shocked = master.copy()
    d = pd.Timestamp("2012-06-15")
    for field in ("Open", "High", "Low", "Close"):
        shocked.loc[d, ("AAA", field)] *= 1.5
    pert, _ = build_generator(master_df=shocked)

    a, b = base.forecasts, pert.forecasts
    before_or_on = a.index <= d
    pd.testing.assert_frame_equal(a[before_or_on], b[before_or_on])   # lag => day d unaffected
    nxt = a.index[a.index > d][0]
    assert not np.allclose(a.loc[nxt, (slice(None), "AAA")], b.loc[nxt, (slice(None), "AAA")])
    # other tickers' raw signals are untouched on d+1 (scalar/vol are per ticker too)
    pd.testing.assert_series_equal(a.loc[nxt, (slice(None), "BBB")], b.loc[nxt, (slice(None), "BBB")])


def test_signs_follow_trend(build_generator):
    """A strongly trending ticker should get a positive momentum forecast, a falling one negative."""
    idx = pd.bdate_range(MASTER_START, MASTER_END)
    rng = np.random.default_rng(5)
    noise = rng.normal(0, 0.005, (len(idx), 2))
    drift = np.where(idx >= "2012-06-01", 1, 0)[:, None] * np.array([[0.01, -0.01]])
    close = 50 * np.exp(np.cumsum(noise + drift, axis=0))
    frames = {}
    for i, t in enumerate(["UP", "DOWN"]):
        frames[t] = pd.DataFrame({"Open": close[:, i], "High": close[:, i] * 1.005,
                                  "Low": close[:, i] * 0.995, "Close": close[:, i],
                                  "Volume": 5e6}, index=idx)
    m = pd.concat(frames, axis=1)
    m.columns.names = ["Ticker", "Price"]
    gen, _ = build_generator(make_env(MOM_ONLY, tickers=["UP", "DOWN"]), master_df=m)
    f = gen.forecasts
    name = "ABSOLUTE_MOMENTUM_SKIP_DAYS_5_LOOKBACK_DAYS_10"
    late = f.loc["2012-07-02":, name]
    assert (late["UP"] > 0).all()
    assert (late["DOWN"] < 0).all()


# ---------------------------------------------------------------- warmup

def test_warmup_rows_formula(build_generator):
    gen, _ = build_generator(make_env(signals=MOM_ONLY))
    expected = (max(5 + 10, VOL_SPAN) + fg.AVG_ABS_MIN_PERIOD - 1) + fg.LAG_DAYS + fg.HOLIDAY_CUSHION_ROWS
    assert gen.warmup_rows == expected


def test_warmup_uses_slowest_signal_in_sweep(build_generator):
    sweep = [{"name": "absolute_momentum",
              "function_args": {"skip_days": 5, "lookback_days": [10, 100]},
              "data_needs": ["log_returns_close_data"]}]
    gen, _ = build_generator(make_env(signals=sweep))
    assert gen.warmup_rows == (5 + 100) + fg.AVG_ABS_MIN_PERIOD - 1 + fg.LAG_DAYS + fg.HOLIDAY_CUSHION_ROWS


def test_padded_period_starts_before_t0_and_keeps_tf(build_generator):
    gen, _ = build_generator()
    p = gen.padded_period
    assert pd.Timestamp(p.t0) < pd.Timestamp(T0)
    assert pd.Timestamp(p.tf) == pd.Timestamp(TF)
    assert len(pd.bdate_range(p.t0, T0)) - 1 >= gen.warmup_rows


def test_client_asked_for_padded_not_requested_period(build_generator):
    gen, client = build_generator()
    _ = gen.forecasts
    _, start, end = client.calls[0]
    assert start == gen.padded_period.t0 and end == gen.padded_period.tf


def test_too_little_history_yields_nan_not_garbage(build_generator, master):
    short = master.loc["2011-06-01":]            # fewer rows than the 500-row scalar warmup
    gen, _ = build_generator(master_df=short)
    f = gen.forecasts
    assert f.isna().all().all()                  # scalar never becomes valid
    assert not np.isinf(f.to_numpy(dtype=float)).any()


def _with_us_holidays():
    cal = CustomBusinessDay(calendar=USFederalHolidayCalendar())
    idx = pd.date_range(MASTER_START, MASTER_END, freq=cal)
    return make_master_prices(index=idx)


@pytest.mark.xfail(
    strict=True,
    reason="HOLIDAY_CUSHION_ROWS=5 is smaller than the ~20 market holidays in a 2-year warmup window, "
           "so the first rows after t0 are NaN with a real trading calendar. Remove marker once fixed.",
)
def test_first_row_populated_on_calendar_with_holidays(build_generator):
    gen, _ = build_generator(master_df=_with_us_holidays())
    first = gen.forecasts.iloc[0]
    assert first.notna().all()


def test_holiday_calendar_still_produces_valid_rows_eventually(build_generator):
    gen, _ = build_generator(master_df=_with_us_holidays())
    f = gen.forecasts
    assert f.iloc[-1].notna().all()
    assert not np.isinf(f.to_numpy()).any()
    assert f.abs().max().max() <= fg.FORECAST_LIMIT


# ---------------------------------------------------------------- bad / awkward data

def test_flat_price_ticker_is_nan_and_does_not_poison_others(build_generator, master):
    m = master.copy()
    for field in ("Open", "High", "Low", "Close"):
        m[("BBB", field)] = 42.0
    gen, _ = build_generator(master_df=m)
    f = gen.forecasts
    assert f.xs("BBB", axis=1, level=1).isna().all().all()
    assert not np.isinf(f.to_numpy()).any()
    assert f.xs("AAA", axis=1, level=1).notna().all().all()
    assert f.xs("CCC", axis=1, level=1).notna().all().all()


def test_isolated_missing_days_do_not_create_infs_or_break_other_tickers(build_generator, master):
    m = master.copy()
    m.loc["2012-03-14", ("AAA", "Close")] = np.nan
    m.loc["2012-03-14", ("AAA", "High")] = np.nan
    m.loc["2012-03-14", ("AAA", "Low")] = np.nan
    gen, _ = build_generator(master_df=m)
    f = gen.forecasts
    assert not np.isinf(f.to_numpy()).any()
    assert f.xs("BBB", axis=1, level=1).notna().all().all()


def test_all_nan_ticker_is_dropped_when_configured(build_generator, master):
    m = master.copy()
    m[("CCC", "Close")] = np.nan
    env = make_env(data_process={"drop_all_nan_tickers": True})
    gen, _ = build_generator(env, master_df=m)
    assert set(gen.forecasts.columns.get_level_values(1)) == {"AAA", "BBB"}


def test_unknown_data_need_surfaces_error(build_generator):
    bad = [{"name": "absolute_momentum", "function_args": {"skip_days": 1, "lookback_days": 5},
            "data_needs": ["nonexistent_data"]}]
    gen, _ = build_generator(make_env(signals=bad))
    with pytest.raises(AttributeError, match="Unknown data need"):
        _ = gen.forecasts


def test_unknown_signal_fails_at_construction(build_generator):
    bad = [{"name": "all_time_high", "function_args": {"lookback_days": 5}, "data_needs": ["close_data"]}]
    with pytest.raises(RuntimeError):
        build_generator(make_env(signals=bad))


def test_scale_invariance_of_prices(build_generator, master):
    """Multiplying all prices by a constant must not change any forecast (everything is relative)."""
    scaled = master.copy()
    for t in TICKERS:
        for field in ("Open", "High", "Low", "Close"):
            scaled[(t, field)] *= 7.3
    a, _ = build_generator()
    b, _ = build_generator(master_df=scaled)
    pd.testing.assert_frame_equal(a.forecasts, b.forecasts, rtol=1e-8, atol=1e-8)


def test_signals_are_independent_of_ticker_set(build_generator, master):
    """Forecast for a ticker must not depend on which other tickers are in the universe."""
    both, _ = build_generator(make_env(tickers=["AAA", "BBB"]))
    solo, _ = build_generator(make_env(tickers=["AAA"]))
    a = both.forecasts.xs("AAA", axis=1, level=1)
    b = solo.forecasts.xs("AAA", axis=1, level=1)
    pd.testing.assert_frame_equal(a, b)
