"""PeriodValidator.py: "period": {"t0": ..., "tf": ...}"""
import pytest

from tradingsys.ValidationModels import ConfigError, validate_config
from tradingsys.ValidationModels.PeriodValidator import PeriodValidator


def test_valid_period():
    validate_config(PeriodValidator, {"t0": "2020-01-01", "tf": "2026-01-01"})


def test_tf_may_be_null_meaning_today():
    validate_config(PeriodValidator, {"t0": "2020-01-01", "tf": None})


@pytest.mark.parametrize("bad_date", ["01/02/2020", "2020-13-01", "2020-02-30", "", 20200101, None])
def test_t0_must_be_a_yyyy_mm_dd_date(bad_date):
    with pytest.raises(ConfigError, match=r"t0: must be a real date written \"YYYY-MM-DD\""):
        validate_config(PeriodValidator, {"t0": bad_date, "tf": "2026-01-01"})


def test_tf_before_t0():
    with pytest.raises(ConfigError, match="tf .* is before t0"):
        validate_config(PeriodValidator, {"t0": "2024-01-01", "tf": "2023-01-01"})


def test_tf_in_the_future():
    with pytest.raises(ConfigError, match="is in the future"):
        validate_config(PeriodValidator, {"t0": "2024-01-01", "tf": "2999-01-01"})


def test_missing_tf():
    with pytest.raises(ConfigError, match="tf: required key is missing"):
        validate_config(PeriodValidator, {"t0": "2024-01-01"})


def test_misspelled_key():
    with pytest.raises(ConfigError, match="did you mean 'tf'"):
        validate_config(PeriodValidator, {"t0": "2024-01-01", "tff": "2025-01-01"})
