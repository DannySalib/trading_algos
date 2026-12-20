"""UniverseValidator.py: "universe": {"tickers": [...]} or {"universe": "NASDAQ"}"""
import pytest

from tradingsys.ValidationModels import ConfigError, validate_config
from tradingsys.ValidationModels.UniverseValidator import UniverseValidator


def test_list_of_tickers():
    validate_config(UniverseValidator, {"tickers": ["SPY", "QQQ", "BRK-B"]})


def test_predefined_universe():
    validate_config(UniverseValidator, {"universe": "NASDAQ"})


def test_unknown_predefined_universe_suggests_the_right_spelling():
    with pytest.raises(ConfigError, match=r"universe: 'nasdaq' is not supported \(did you mean 'NASDAQ'\?\)"):
        validate_config(UniverseValidator, {"universe": "nasdaq"})


def test_needs_tickers_or_universe():
    with pytest.raises(ConfigError, match="give either"):
        validate_config(UniverseValidator, {})


def test_not_both_tickers_and_universe():
    with pytest.raises(ConfigError, match="both .* are set"):
        validate_config(UniverseValidator, {"universe": "NASDAQ", "tickers": ["SPY"]})


def test_empty_ticker_list():
    with pytest.raises(ConfigError, match="tickers: is empty"):
        validate_config(UniverseValidator, {"tickers": []})


def test_bad_ticker_is_pointed_at_by_its_position():
    with pytest.raises(ConfigError, match=r"tickers\[1\]: 'qqq' must be uppercase \(did you mean 'QQQ'\?\)"):
        validate_config(UniverseValidator, {"tickers": ["SPY", "qqq"]})


@pytest.mark.parametrize("bad_ticker, reason", [(5, "must be text"), ("", "is blank"), (" SPY", "has spaces around it")])
def test_other_bad_tickers(bad_ticker, reason):
    with pytest.raises(ConfigError, match=reason):
        validate_config(UniverseValidator, {"tickers": [bad_ticker]})


def test_duplicate_tickers():
    with pytest.raises(ConfigError, match="the same ticker more than once: SPY"):
        validate_config(UniverseValidator, {"tickers": ["SPY", "QQQ", "SPY"]})


def test_tickers_must_be_a_list():
    with pytest.raises(ConfigError, match="tickers: Input should be a valid list"):
        validate_config(UniverseValidator, {"tickers": "SPY"})
