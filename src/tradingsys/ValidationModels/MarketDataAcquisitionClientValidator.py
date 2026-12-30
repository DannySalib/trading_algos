from __future__ import annotations

from pydantic import RootModel, field_validator

from ..MarketStructure.MarketDataAcquisitionClient import MarketDataAcquisitionClient
from .BaseValidator import check_choice


class MarketDataAcquisitionClientValidator(RootModel[str]):
    """ "market_daq_client": "yfinance" """

    @field_validator("root", mode="before")
    @classmethod
    def must_be_a_supported_client(cls, value):
        return check_choice(value, MarketDataAcquisitionClient)
