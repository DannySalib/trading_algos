from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .fetch_data import yfinance_market_data_getter


class MarketDataAcquisitionClients(StrEnum):
    YFINANCE = "yfinance"


_GETTERS = {MarketDataAcquisitionClients.YFINANCE: yfinance_market_data_getter}


@dataclass
class MarketDataAcquisition:
    client: MarketDataAcquisitionClients

    def __post_init__(self):
        # An unknown value raises a ValueError that already names it.
        self.client = MarketDataAcquisitionClients(self.client)

    @property
    def data_getter(self):
        return _GETTERS[self.client]
