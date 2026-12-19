"""TradingSystemEnvironmentValidator.py: the whole tradingsysenv.json, each key checked by its own validator"""
import copy
import json

import pytest

from tradingsys.TradingSystemEnvironmentConstants import TRADING_SYSTEM_ENVIRONMENT_LOAD_DEFAULT_PATH
from tradingsys.ValidationModels import ConfigError, TradingSystemEnvironmentValidator, validate_config


@pytest.fixture
def config():
    """A fresh copy of the json that ships with the project (known to be good)."""
    with open(TRADING_SYSTEM_ENVIRONMENT_LOAD_DEFAULT_PATH, encoding="utf-8") as f:
        return json.load(f)


def check(config):
    validate_config(TradingSystemEnvironmentValidator, config, source="tradingsysenv.json")


def test_the_shipped_config_is_valid(config):
    check(config)


def test_errors_say_which_key_is_wrong(config):
    config["period"]["t0"] = "yesterday"
    with pytest.raises(ConfigError, match="period.t0: must be a real date"):
        check(config)


def test_errors_inside_a_signal_say_which_one(config):
    config["signals"][1]["args"]["lookback_days"] = [64, -1]
    with pytest.raises(ConfigError, match=r"signals\[1\].args: lookback_days\[1\] must be at least 1"):
        check(config)


def test_all_problems_in_different_sections_are_reported_together(config):
    config["period"]["t0"] = "yesterday"
    config["market_daq_client"] = "yfinanse"
    config["benchmark_ticker"] = "QQQ"
    with pytest.raises(ConfigError, match="3 problems") as e:
        check(config)
    assert "period.t0" in str(e.value)
    assert "market_daq_client" in str(e.value)
    assert "benchmark_ticker" in str(e.value)


def test_misspelled_top_level_key(config):
    config["benchmark_tickr"] = config.pop("benchmark_ticker")
    with pytest.raises(ConfigError, match=r"unknown key 'benchmark_tickr' \(did you mean 'benchmark_ticker'\?\)"):
        check(config)


def test_missing_top_level_key(config):
    del config["signals"]
    with pytest.raises(ConfigError, match="signals: required key is missing"):
        check(config)


def test_json_that_is_not_an_object():
    with pytest.raises(ConfigError, match=r"\(top level\): must be an object"):
        validate_config(TradingSystemEnvironmentValidator, [])


def test_signals_cannot_be_empty(config):
    config["signals"] = []
    with pytest.raises(ConfigError, match="signals: is empty"):
        check(config)


def test_the_same_signal_listed_twice(config):
    config["signals"].append(copy.deepcopy(config["signals"][0]))
    with pytest.raises(ConfigError, match=r"entry 2 repeats entry 0: absolute_momentum\(lookback_days=64, skip_days=5\)"):
        check(config)


def test_the_same_signal_written_with_args_in_another_order_is_still_a_repeat(config):
    config["signals"].append({"name": "absolute_momentum", "args": {"lookback_days": 64, "skip_days": 5}})
    with pytest.raises(ConfigError, match="repeats entry 0"):
        check(config)


def test_signals_that_only_overlap_in_name_are_fine(config):
    config["signals"].append({"name": "absolute_momentum", "args": {"skip_days": 10, "lookback_days": 64}})
    check(config)
