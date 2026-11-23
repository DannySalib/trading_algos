from __future__ import annotations

from datetime import date , timedelta

from dataclasses import dataclass
from enum import StrEnum

from .fetch_data import fetch_data

class MacroEconDataAcquisitionClient(StrEnum):
    FRED = "fred"

@dataclass
class MacroEconDataAcquisition:
    client: MacroEconDataAcquisitionClient

    def __post_init__(self):
        try:
            self.client = MacroEconDataAcquisitionClient(self.client)
        except ValueError as e:
            raise ValueError(f'Unrecognized Macro Economic Data Acquisition Platform: {self.client}')

    @property
    def data_getter(self):
        ...
