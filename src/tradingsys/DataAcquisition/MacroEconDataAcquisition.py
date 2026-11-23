from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .fetch_data import fred_macro_econ_data_fetcher


class MacroEconDataAcquisitionClient(StrEnum):
    FRED = "fred"


_GETTERS = {MacroEconDataAcquisitionClient.FRED: fred_macro_econ_data_fetcher}


@dataclass
class MacroEconDataAcquisition:
    client: MacroEconDataAcquisitionClient

    def __post_init__(self):
        self.client = MacroEconDataAcquisitionClient(self.client)

    @property
    def data_getter(self):
        return _GETTERS[self.client]
