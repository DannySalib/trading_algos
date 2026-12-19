"""MarketDataAcquisitionClientValidator.py: "market_daq_client": "yfinance" """
import pytest

from tradingsys.ValidationModels import ConfigError, validate_config
from tradingsys.ValidationModels.MarketDataAcquisitionClientValidator import MarketDataAcquisitionClientValidator


def test_supported_client():
    validate_config(MarketDataAcquisitionClientValidator, "yfinance")


def test_typo_suggests_the_right_spelling():
    with pytest.raises(ConfigError, match=r"'yfinanse' is not supported \(did you mean 'yfinance'\?\)"):
        validate_config(MarketDataAcquisitionClientValidator, "yfinanse")


def test_not_text():
    with pytest.raises(ConfigError, match="must be text, one of: yfinance \\(got 5\\)"):
        validate_config(MarketDataAcquisitionClientValidator, 5)
