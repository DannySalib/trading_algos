"""BaseValidator.py: every validator reports problems the same way: one ConfigError, listing the path and the reason."""
import pytest

from tradingsys.ValidationModels.BaseValidator import (
    BaseValidator, ConfigError, check_choice, did_you_mean, validate_config,
)


class Example(BaseValidator):
    name: str
    size: int


def test_valid_data_passes():
    validate_config(Example, {"name": "a", "size": 1})


def test_error_message_names_the_source_and_the_key():
    with pytest.raises(ConfigError, match=r"my\.json has 1 problem:\n  1. size:"):
        validate_config(Example, {"name": "a", "size": "big"}, source="my.json")


def test_every_problem_is_reported_at_once():
    with pytest.raises(ConfigError, match="2 problems") as e:
        validate_config(Example, {"name": 1, "size": "big"})
    assert "name:" in str(e.value) and "size:" in str(e.value)


def test_missing_key():
    with pytest.raises(ConfigError, match="size: required key is missing"):
        validate_config(Example, {"name": "a"})


def test_misspelled_key_gets_a_suggestion():
    with pytest.raises(ConfigError, match=r"unknown key 'nme' \(did you mean 'name'\?\)"):
        validate_config(Example, {"nme": "a", "size": 1})


def test_not_an_object():
    with pytest.raises(ConfigError, match="must be an object with keys: name, size"):
        validate_config(Example, [1, 2])


def test_check_choice():
    assert check_choice("FRED", ["FRED"]) == "FRED"
    with pytest.raises(ValueError, match="Choose one of: FRED"):
        check_choice("BLS", ["FRED"])


def test_did_you_mean_ignores_capitalisation():
    assert "'FRED'" in did_you_mean("fred", ["FRED"])
    assert did_you_mean("zzzz", ["FRED"]) == ""
