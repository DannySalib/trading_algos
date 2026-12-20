"""SignalValidator.py: {"name": "absolute_momentum", "args": {...}}, checked against the functions in SignalFunctions.py"""
import pytest

from tradingsys.ValidationModels import ConfigError, validate_config
from tradingsys.ValidationModels.SignalValidator import SignalValidator, available_signals


def test_available_signals_come_from_SignalFunctions():
    assert available_signals() == {
        "absolute_momentum": ["lookback_days", "skip_days"],
        "donchain_breakout": ["lookback_days"],
    }


def test_valid_signal_with_lists_and_numbers():
    validate_config(SignalValidator, {"name": "absolute_momentum", "args": {"skip_days": 5, "lookback_days": [64, 107]}})


def test_skip_days_may_be_zero():
    validate_config(SignalValidator, {"name": "absolute_momentum", "args": {"skip_days": 0, "lookback_days": 64}})


def test_unknown_signal_name_suggests_the_right_one():
    with pytest.raises(ConfigError, match=r"name: 'donchian_breakout' is not supported \(did you mean 'donchain_breakout'\?\)"):
        validate_config(SignalValidator, {"name": "donchian_breakout", "args": {"lookback_days": 64}})


def test_things_in_SignalFunctions_that_are_not_signals_are_rejected():
    with pytest.raises(ConfigError, match="'np' is not supported"):
        validate_config(SignalValidator, {"name": "np", "args": {}})


def test_misspelled_arg():
    with pytest.raises(ConfigError, match=r"args: 'lookbak_days' is not an argument \(did you mean 'lookback_days'\?\)"):
        validate_config(SignalValidator, {"name": "donchain_breakout", "args": {"lookbak_days": 64}})


def test_missing_arg():
    with pytest.raises(ConfigError, match="args: 'skip_days' is missing"):
        validate_config(SignalValidator, {"name": "absolute_momentum", "args": {"lookback_days": 64}})


def test_error_tells_which_args_the_signal_takes():
    with pytest.raises(ConfigError, match="absolute_momentum takes: lookback_days, skip_days"):
        validate_config(SignalValidator, {"name": "absolute_momentum", "args": {}})


@pytest.mark.parametrize("value, reason", [
    (1.5, "must be a whole number"),
    ("64", "must be a whole number"),
    (True, "must be a whole number"),
    (0, "must be at least 1"),
    (-5, "must be at least 1"),
    ([], "is an empty list"),
    ([64, 64], "repeats a value"),
])
def test_bad_lookback_days(value, reason):
    with pytest.raises(ConfigError, match=reason):
        validate_config(SignalValidator, {"name": "donchain_breakout", "args": {"lookback_days": value}})


def test_bad_value_inside_a_list_is_pointed_at_by_position():
    with pytest.raises(ConfigError, match=r"lookback_days\[2\] must be at least 1"):
        validate_config(SignalValidator, {"name": "donchain_breakout", "args": {"lookback_days": [64, 107, -1]}})


def test_args_must_be_an_object():
    with pytest.raises(ConfigError, match="args: must be an object"):
        validate_config(SignalValidator, {"name": "donchain_breakout", "args": [64]})
