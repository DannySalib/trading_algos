from __future__ import annotations

from pydantic import RootModel, field_validator

from ..MacroEcon import MacroEconDataAcquisitionClient
from .BaseValidator import check_choice


class MacroEconDataAcquisitionClientValidator(RootModel[str]):
    """ "macro_econ_daq_client": "FRED" """

    @field_validator("root", mode="before")
    @classmethod
    def must_be_a_supported_client(cls, value):
        return check_choice(value, MacroEconDataAcquisitionClient)
