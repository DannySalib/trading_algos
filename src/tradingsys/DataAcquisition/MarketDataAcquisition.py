from __future__ import annotations

from datetime import date , timedelta

from dataclasses import dataclass
from enum import StrEnum

from .fetch_data import fetch_data

class MarketDataAcquisitionClients(StrEnum):
    YFINANCE = "yfinance"

@dataclass
class MarketDataAcquisition:
    client: MarketDataAcquisitionClients

    def __post_init__(self):
        try:
            self.client = MarketDataAcquisitionClients(self.client)
        except ValueError as e:
            raise ValueError(f'Unrecognized Market Data Acquisition Platform: {self.client}')

    @property
    def data_getter(self):
        match self.client:
            case MarketDataAcquisitionClients.YFINANCE: 
                from .MarketDataAcquisition import fetch_yfinance_market_data
                return fetch_yfinance_market_data
            case _: 
                raise NotImplementedError(f'Cannot fetch data for platform: {platform.name}')

async def fetch_yfinance_market_data(
    batch: list[str],
    t0: date,
    tf: date,
):
    import yfinance as yf 
    downloader = yf.download

    kwargs = dict(
        start=t0,
        end=tf + timedelta(days=1),
        group_by="ticker",
        threads=False,
        auto_adjust=True,
        progress=False,
    )

    return await fetch_data(downloader, kwargs, batch)
