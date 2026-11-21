from __future__ import annotations

from enum import StrEnum
from dataclasses import dataclass

class DataAcquisitionClients(StrEnum):
    YFINANCE = "yfinance"

@dataclass
class DataAcquisitionPlatform:
    platform: DataAcquisitionClients

    def __post_init__(self):
        try:
            platform = DataAcquisitionClients(self.platform)
        except ValueError as e:
            raise ValueError(f'Unrecognized Data Acquisition Platform: {self.platform}')
        self.platform = platform

    @property
    def data_getter(self):
        match self.platform:
            case DataAcquisitionClients.YFINANCE: 
                from .DataAcquisition import fetch_yfinance_data
                return fetch_yfinance_data
            case _: 
                raise NotImplementedError(f'Cannot fetch data for platform: {platform.name}')
