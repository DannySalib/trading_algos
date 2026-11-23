from __future__ import annotations

from typing import Callable
from dataclasses import dataclass
from joblib import Memory 
import asyncio 
from functools import cached_property
from datetime import date 

import pandas as pd  

from .Period import Period
from .Universe import Universe
from .Forecast import Forecast
from .Market import  Market
from .DataAcquisition import DataAcquisition
from .RobCarver import FORECAST_LOOKBACK

MEMORY_LOCATION = ".tradingsyscache"
memory = Memory(MEMORY_LOCATION, verbose=0)

@dataclass
class TradingSystemEnvironment:
    period: Period 
    data_acquisition: DataAcquisition
    universe: Universe
    forecast: Forecast

    def __post_init__(self):
        self.period = Period(**self.period)
        self.data_acquisition = DataAcquisition(**self.data_acquisition)
        self.universe = Universe(**self.universe)
        self.forecast = Forecast(**self.forecast)

    @cached_property
    def market(self) -> Market:
        return  Market(self.market_data_getter)

    @cached_property
    def forecast_data(self) -> pd.DataFrame:
        return self.forecast.get_forecast_data(self.market)

    @property
    def lookback(self) -> int:
        return max(
            self.forecast.lookback,
            self.market.lookback,    # always a year regardless of given period 
            FORECAST_LOOKBACK,
        )

    @property
    def market_data_getter(self) -> Callable[[], pd.DataFrame]:
        return lambda: get_market_data(
            self.data_acquisition.market.data_getter,
            self.universe,
            self.period.padded(self.lookback),
        )

@memory.cache
def get_market_data(
    market_data_getter: Callable[[list[str], date, date], pd.DataFrame],
    universe: Universe, 
    period: Period,) -> pd.DataFrame:
    return asyncio.run(market_data_getter(
            universe.tickers, 
            period.t0, 
            period.tf
        )
    )

    

    