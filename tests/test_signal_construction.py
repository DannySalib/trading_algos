import numpy as np
import pandas as pd
import pytest

from tradingsys.forecasting import signal
from tradingsys.models.signal_model import SignalModel


def sm(name="absolute_momentum", args=None, needs=("log_returns_close_data",)):
    return SignalModel(
        name=name,
        function_args=args if args is not None else {"skip_days": 5, "lookback_days": [10, 15]},
        data_needs=list(needs),
    )


def test_sweep_expands_to_cartesian_product():
    sigs = signal.construct_signals([sm(args={"skip_days": [1, 2], "lookback_days": [10, 20, 30]})])
    assert len(sigs) == 6


def test_scalar_args_do_not_expand():
    assert len(signal.construct_signals([sm(args={"skip_days": 5, "lookback_days": 10})])) == 1


def test_names_unique_and_deterministic():
    sigs = signal.construct_signals([sm(), sm("donchain_breakout", {"lookback_days": [10, 15]},
                                              ["high_data", "low_data", "close_data"])])
    names = [s.name for s in sigs]
    assert len(set(names)) == len(names) == 4
    assert "ABSOLUTE_MOMENTUM_SKIP_DAYS_5_LOOKBACK_DAYS_10" in names
    assert "DONCHAIN_BREAKOUT_LOOKBACK_DAYS_15" in names


def test_each_expanded_signal_gets_its_own_args():
    sigs = signal.construct_signals([sm(args={"skip_days": 0, "lookback_days": [2, 3]})])
    r = pd.Series([1.0, 2.0, 4.0, 8.0])
    out = {s.name: s.create_raw_signal(log_returns_close_data=r) for s in sigs}
    assert out["ABSOLUTE_MOMENTUM_SKIP_DAYS_0_LOOKBACK_DAYS_2"].iloc[-1] == 12.0
    assert out["ABSOLUTE_MOMENTUM_SKIP_DAYS_0_LOOKBACK_DAYS_3"].iloc[-1] == 14.0


def test_unknown_signal_name_raises_runtime_error():
    with pytest.raises(RuntimeError, match="Failed to initialize"):
        signal.construct_signals([sm("all_time_high", {"lookback_days": 10}, ["close_data"])])


def test_bad_args_raise_runtime_error():
    with pytest.raises(RuntimeError):
        signal.construct_signals([sm(args={"lookback_days": 10})])  # missing skip_days


def test_infinite_values_become_nan(caplog):
    s = signal.construct_signals([sm(args={"skip_days": 0, "lookback_days": 1})])[0]
    # pandas rolling sums already turn inf into NaN, so force a raw function that returns inf
    s._signal_function = lambda log_returns_close_data: log_returns_close_data
    with caplog.at_level("WARNING"):
        raw = s.create_raw_signal(log_returns_close_data=pd.DataFrame({"A": [1.0, np.inf, -np.inf, 2.0]}))
    assert raw["A"].isna().tolist() == [False, True, True, False]
    assert "infinite" in caplog.text


def test_warmup_rows_sum_of_day_args_and_max_of_sweeps():
    assert sm().warmup_rows == 5 + 15
    assert sm("donchain_breakout", {"lookback_days": [10, 15, 12]}, ["close_data"]).warmup_rows == 15
