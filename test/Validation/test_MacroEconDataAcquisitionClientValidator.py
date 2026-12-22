"""MacroEconDataAcquisitionClientValidator.py: "macro_econ_daq_client": "FRED" """
import pytest

from tradingsys.ValidationModels import ConfigError, validate_config
from tradingsys.ValidationModels._MacroEconDataAcquisitionClientValidator import MacroEconDataAcquisitionClientValidator


def test_supported_client():
    validate_config(MacroEconDataAcquisitionClientValidator, "FRED")


def test_capitalisation_matters_and_the_error_says_so():
    with pytest.raises(ConfigError, match=r"'fred' is not supported \(did you mean 'FRED'\?\)"):
        validate_config(MacroEconDataAcquisitionClientValidator, "fred")


def test_null():
    with pytest.raises(ConfigError, match="got null"):
        validate_config(MacroEconDataAcquisitionClientValidator, None)
