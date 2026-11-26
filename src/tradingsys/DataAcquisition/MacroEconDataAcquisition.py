from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .fetch_data import fred_macro_econ_data_fetcher
from .MacroEconDataTransformation import transform_macro_econ_data

class MacroEconDataAcquisitionClient(StrEnum):
    FRED = "fred"


MACRO_ECON_DATA_FETCHERS = {MacroEconDataAcquisitionClient.FRED: fred_macro_econ_data_fetcher}


@dataclass
class MacroEconDataAcquisition:
    client: MacroEconDataAcquisitionClient

    def __post_init__(self):
        self.client = MacroEconDataAcquisitionClient(self.client)

    @property
    def data_getter(self):
        async def getter(t0, tf):
            macro_econ_data_fetcher = MACRO_ECON_DATA_FETCHERS[self.client]
            data = await macro_econ_data_fetcher(t0, tf)
            return transform_macro_econ_data(data).ffill()
        return getter


