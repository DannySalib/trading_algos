"""BenchmarkTickerValidator.py: "benchmark_ticker": "SPY" """
import pytest

from tradingsys.ValidationModels import ConfigError, validate_config
from tradingsys.ValidationModels.BenchmarkTickerValidator import BenchmarkTickerValidator


def test_supported_benchmark():
    validate_config(BenchmarkTickerValidator, "SPY")


def test_unsupported_benchmark_lists_the_supported_ones():
    with pytest.raises(ConfigError, match="'QQQ' is not supported. Choose one of: SPY"):
        validate_config(BenchmarkTickerValidator, "QQQ")
