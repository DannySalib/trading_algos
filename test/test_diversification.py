"""Combining things the Rob Carver way.

    1. diversification.py   - the multiplier that puts back the size lost by averaging
    2. Solver.py            - minimum variance weights
    3. Forecast.combined    - rules of one ticker  -> one forecast per ticker
    4. PositionSignal.portfolio - tickers          -> one weighted portfolio

1 and 2 use small made-up data (fast, you can see the answer by eye).
3 and 4 use the real environment, like the other test files.
"""
import numpy as np
import pandas as pd
import pytest

from tradingsys.Period import Period
from tradingsys.Solver import MinimumVarianceSolver, minimum_forecast_variance
from tradingsys.diversification import (
    collapse_from_diversification,
    get_diversification_multiplier,
)
from tradingsys.TradingSystemEnvironmentConstants import (
    BDAYS_IN_YEAR,
    DIVERSIFICATION_MULTIPLIER_MAX,
    FORECAST_LIMIT,
    PORTFOLIO_MAX_LEVERAGE,
    SOLVER_GAP_DAYS,
    SOLVER_LOOKBACK_DAYS,
    SOLVER_SHRINKAGE,
)

N_DAYS = 3 * BDAYS_IN_YEAR  # enough history for the 1 year correlation / solver warm-up


# ---------------------------------------------------------------- made-up data
def random_rules(n_rules, seed=0):
    """Independent random 'forecasts': time x rules."""
    rng = np.random.default_rng(seed)
    index = pd.bdate_range("2018-01-01", periods=N_DAYS)
    return pd.DataFrame(
        rng.normal(size=(N_DAYS, n_rules)),
        index=index,
        columns=[f"rule{i}" for i in range(n_rules)],
    )


# rule0 is 0.6 correlated with rule1 and rule2 (which are uncorrelated with each other)
CORR_WITH_A_SHORT = np.array([[1, .6, .6], [.6, 1, 0], [.6, 0, 1]])


def equal_weights(df):
    return pd.DataFrame(1 / df.shape[1], index=df.index, columns=df.columns)


# ------------------------------------------------------------ diversification.py
def test_multiplier_is_1_when_rules_are_identical():
    """Averaging identical rules shrinks nothing, so there is nothing to scale back up."""
    one_rule = random_rules(1)["rule0"]
    rules = pd.DataFrame({"a": one_rule, "b": one_rule, "c": one_rule})

    dm = get_diversification_multiplier(rules, equal_weights(rules))

    assert dm.iloc[-1] == pytest.approx(1.0)


def test_multiplier_is_sqrt_n_when_rules_are_uncorrelated():
    """4 uncorrelated rules averaged: spread shrinks by sqrt(4)=2, so multiply by 2."""
    rules = random_rules(4)

    dm = get_diversification_multiplier(rules, equal_weights(rules))

    assert dm.iloc[-1] == pytest.approx(2.0, rel=0.05)


def test_multiplier_is_capped():
    """16 uncorrelated rules would give 4, but the cap is lower."""
    rules = random_rules(16)

    dm = get_diversification_multiplier(rules, equal_weights(rules))

    assert dm.iloc[-1] == DIVERSIFICATION_MULTIPLIER_MAX


def test_multiplier_is_1_while_there_are_no_weights_yet():
    rules = random_rules(3)
    no_weights = equal_weights(rules) * np.nan

    dm = get_diversification_multiplier(rules, no_weights)

    assert (dm == 1.0).all()


def test_multiplier_is_point_in_time():
    """Today's multiplier must not change if we delete the future."""
    rules = random_rules(3)
    weights = equal_weights(rules)
    cut = 600

    full = get_diversification_multiplier(rules, weights)
    cut_only = get_diversification_multiplier(rules.iloc[:cut], weights.iloc[:cut])

    pd.testing.assert_series_equal(cut_only, full.iloc[:cut])


def test_collapse_weights_the_rules_then_applies_multiplier():
    """Two tickers with two rules each -> one column per ticker."""
    rules = pd.concat({"A": random_rules(2, seed=1), "B": random_rules(2, seed=2)}, axis=1)
    weights = pd.DataFrame(0.5, index=rules.index, columns=rules.columns)

    combined = collapse_from_diversification(rules, weights)

    dm_a = get_diversification_multiplier(rules["A"], weights["A"])
    expected_a = (rules["A"] * 0.5).sum(axis=1) * dm_a
    assert list(combined.columns) == ["A", "B"]
    pd.testing.assert_series_equal(combined["A"], expected_a, check_names=False)


def test_collapse_is_nan_until_weights_exist():
    rules = pd.concat({"A": random_rules(2)}, axis=1)
    weights = pd.DataFrame(0.5, index=rules.index, columns=rules.columns)
    weights.iloc[:300] = np.nan  # the solver has not produced weights yet

    combined = collapse_from_diversification(rules, weights)

    assert combined.iloc[:300].isna().all().all()
    assert combined.iloc[300:].notna().all().all()


# --------------------------------------------------------------------- Solver.py
def test_min_variance_weights_sum_to_one():
    w = minimum_forecast_variance(random_rules(5))

    assert w.sum() == pytest.approx(1.0)


def test_min_variance_never_shorts_a_rule():
    """rule0 is 0.6 correlated with rule1 and rule2, which are uncorrelated with each other.
    Unconstrained, the best hedge is SHORT rule0 (-1/3, 2/3, 2/3).
    Long-only pins rule0 at 0 before shrinkage, so it keeps only its equal-weight share."""
    rules = random_rules(3) @ np.linalg.cholesky(CORR_WITH_A_SHORT).T

    w = minimum_forecast_variance(rules)

    assert w[0] == pytest.approx(SOLVER_SHRINKAGE / 3, abs=0.01)
    assert w.sum() == pytest.approx(1.0)


def test_min_variance_ignores_how_big_a_rule_is():
    """Weights come from correlations, so making one rule 3x bigger changes nothing."""
    rules = random_rules(3)
    bigger = rules.copy()
    bigger["rule0"] *= 3

    assert minimum_forecast_variance(bigger) == pytest.approx(minimum_forecast_variance(rules))


def test_min_variance_puts_more_weight_on_the_rule_that_diversifies():
    """rule0 and rule1 are 0.9 correlated, rule2 is independent. rule2 is the diversifier."""
    H = np.array([[1, .9, 0], [.9, 1, 0], [0, 0, 1]])
    rules = random_rules(3) @ np.linalg.cholesky(H).T

    w = minimum_forecast_variance(rules)

    assert w[2] > w[0] and w[2] > w[1]


def test_min_variance_is_not_worse_than_equal_weights():
    rules = random_rules(3) @ np.linalg.cholesky(CORR_WITH_A_SHORT).T
    corr = rules.corr().to_numpy()

    w = minimum_forecast_variance(rules)
    equal = np.full(3, 1 / 3)

    assert w @ corr @ w <= equal @ corr @ equal


def test_min_variance_copes_with_a_rule_stuck_at_a_constant():
    """A forecast pinned at the +20 cap for the whole window has no correlation. Don't crash."""
    rules = random_rules(3)
    rules["rule0"] = 20.0

    w = minimum_forecast_variance(rules)

    assert w.sum() == pytest.approx(1.0)


def make_solver_input():
    """Two groups (think: two tickers) of three columns (think: three rules)."""
    rules = pd.concat({"A": random_rules(3, seed=1), "B": random_rules(3, seed=2)}, axis=1)
    period = Period(rules.index[0].date(), rules.index[-1].date())
    return rules, MinimumVarianceSolver(period)


def test_solver_weights_start_after_warmup_and_sum_to_one():
    rules, solver = make_solver_input()

    w = solver.weights(rules)

    first = SOLVER_LOOKBACK_DAYS + SOLVER_GAP_DAYS  # train on a year, then skip the gap
    assert w.index.equals(rules.index)
    assert w.iloc[:first].isna().all().all()
    totals = w.iloc[first:].T.groupby(level=0).sum().T
    assert np.allclose(totals, 1.0)


def test_solver_weights_are_point_in_time():
    """Rewriting the data after row r must not change any weight dated up to r + gap."""
    rules, solver = make_solver_input()
    r = 600
    changed = rules.copy()
    changed.iloc[r:] = np.random.default_rng(99).normal(scale=5, size=changed.iloc[r:].shape)

    w = solver.weights(rules)
    w_changed = solver.weights(changed)

    safe = rules.index[r + SOLVER_GAP_DAYS]
    pd.testing.assert_frame_equal(w_changed.loc[:safe], w.loc[:safe])
    assert not np.allclose(w_changed.iloc[-1], w.iloc[-1])  # sanity: the change does matter later


# -------------------------------------------------------------- Forecast.combined
def test_combined_forecast_has_one_column_per_ticker(env):
    assert set(env.forecast.combined.columns) == set(env.universe.tickers)


def test_combined_forecast_is_within_the_limit(env):
    assert env.forecast.combined.abs().max().max() <= FORECAST_LIMIT


def test_rule_weights_sum_to_one_for_every_ticker(env):
    w = env.period.during(env.solver.weights(env.forecast.raw))

    totals = w.T.groupby(level=0).sum().T

    assert np.allclose(totals, 1.0)


def test_combined_forecast_is_weighted_rules_times_multiplier(env):
    raw = env.forecast.raw
    w = env.solver.weights(raw)
    ticker = env.universe.tickers[0]

    plain_average = (raw[ticker] * w[ticker]).sum(axis=1, min_count=1)
    dm = get_diversification_multiplier(raw[ticker], w[ticker])
    expected = (plain_average * dm).clip(-FORECAST_LIMIT, FORECAST_LIMIT)

    pd.testing.assert_series_equal(
        env.period.during(env.forecast.combined[ticker]),
        env.period.during(expected),
        check_names=False,
    )


def test_multiplier_never_makes_the_combined_forecast_smaller(env):
    raw = env.forecast.raw
    w = env.solver.weights(raw)
    plain_average = (raw * w).T.groupby(level=0).sum(min_count=1).T

    combined = env.period.during(env.forecast.combined)
    plain_average = env.period.during(plain_average)

    assert (combined.abs() >= plain_average.abs() - 1e-9).all().all()


# ----------------------------------------------------------- PositionSignal.portfolio
def test_portfolio_matches_combined_positions_in_shape(env):
    ps = env.position_signal

    assert ps.portfolio.index.equals(ps.combined.index)
    assert list(ps.portfolio.columns) == list(ps.combined.columns)


def test_portfolio_is_within_max_leverage(env):
    assert env.position_signal.portfolio.abs().max().max() <= PORTFOLIO_MAX_LEVERAGE


def test_portfolio_goes_the_same_direction_as_combined(env):
    """Weights are long-only and the multiplier is positive, so no position may flip sign."""
    ps = env.position_signal

    assert (np.sign(ps.portfolio) * np.sign(ps.combined) >= 0).all().all()


def test_ticker_weights_sum_to_one_and_portfolio_is_weights_times_multiplier(env):
    ps = env.position_signal
    positions = ps._combined_full_history  # full history: the solver trains on rows before t0
    returns = positions.shift(1) * env.market.simple_return.reindex_like(positions)
    w = env.solver.weights(pd.concat({"all": returns}, axis=1))["all"]

    assert np.allclose(env.period.during(w).sum(axis=1), 1.0)

    dm = get_diversification_multiplier(returns, w)
    expected = env.period.during((positions * w).mul(dm, axis=0))
    expected = expected.clip(-PORTFOLIO_MAX_LEVERAGE, PORTFOLIO_MAX_LEVERAGE)
    pd.testing.assert_frame_equal(ps.portfolio, expected)

def test_solver_handles_groups_that_start_on_different_days():
    """A ticker that launched later must not leave holes in the other tickers' weights."""
    rules, solver = make_solver_input()
    rules.iloc[:110, rules.columns.get_loc("B")] = np.nan

    w = solver.weights(rules)

    assert w.iloc[-200:].notna().all().all()