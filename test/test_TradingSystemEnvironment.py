"""TradingSystemEnvironment.load(): the json file is validated before anything is built from it."""
import json

import pytest

from tradingsys import TradingSystemEnvironment
from tradingsys.TradingSystemEnvironmentConstants import TRADING_SYSTEM_ENVIRONMENT_LOAD_DEFAULT_PATH
from tradingsys.ValidationModels import ConfigError


@pytest.fixture
def config():
    with open(TRADING_SYSTEM_ENVIRONMENT_LOAD_DEFAULT_PATH, encoding="utf-8") as f:
        return json.load(f)


def write_json(tmp_path, text):
    path = tmp_path / "env.json"
    path.write_text(text, encoding="utf-8")
    return path


def test_the_shipped_config_loads():
    assert TradingSystemEnvironment.load(validate=False).benchmark_ticker == "SPY"


def test_a_wrong_value_names_the_file_and_the_key(tmp_path, config):
    config["benchmark_ticker"] = "SPX"
    path = write_json(tmp_path, json.dumps(config))
    with pytest.raises(ConfigError, match=r"env\.json has 1 problem:\n  1. benchmark_ticker:"):
        TradingSystemEnvironment.load(path)


def test_broken_json_says_where_the_syntax_error_is(tmp_path):
    path = write_json(tmp_path, '{"period": {"t0": "2020-01-01",}}')
    with pytest.raises(ConfigError, match=r"env\.json is not valid json: .* line 1 column"):
        TradingSystemEnvironment.load(path)


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError, match="Could not load trading system environment"):
        TradingSystemEnvironment.load(tmp_path / "nope.json")
