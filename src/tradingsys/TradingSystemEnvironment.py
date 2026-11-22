from __future__ import annotations

from typing import Callable
from dataclasses import dataclass
from joblib import Memory 
import asyncio 
from functools import cached_property

import pandas as pd  

from .Period import Period
from .DataAcquisitionPlatform import DataAcquisitionPlatform
from .Universe import Universe
from .Forecast import Forecast
from .Market import  Market
from .RobCarver import LOOKBACK as RC_LOOKBACK

MEMORY_LOCATION = ".tradingsyscache"
memory = Memory(MEMORY_LOCATION, verbose=0)

@dataclass
class TradingSystemEnvironment:
    period: Period 
    data_acquisition_platform: DataAcquisitionPlatform
    universe: Universe
    forecast: Forecast

    def __post_init__(self):
        self.period = Period(**self.period)
        self.data_acquisition_platform = DataAcquisitionPlatform(**self.data_acquisition_platform)
        self.universe = Universe(**self.universe)
        self.forecast = Forecast(**self.forecast)

    @cached_property
    def market(self):
        return  Market(self.data_getter)

    @cached_property
    def forecast_data(self):
        return self.forecast.get_forecast_data(self.market)

    @property
    def lookback(self):
        return max(
            self.forecast.lookback,
            self.market.lookback,    # always a year regardless of given period 
            RC_LOOKBACK,
        )

    @property
    def data_getter(self) -> Callable[[], pd.DataFrame]:
        return lambda: get_data(
            self.universe,
            self.period.padded(self.lookback),
            self.data_acquisition_platform
        )

@memory.cache
def get_data(universe: Universe, period: Period, platform: DataAcquisitionPlatform):
    return asyncio.run(platform.data_getter(
            universe.tickers, 
            period.t0, 
            period.tf
        )
    )

    

    