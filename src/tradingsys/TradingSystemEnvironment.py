from __future__ import annotations

from dataclasses import dataclass
from joblib import Memory 
import asyncio 
from functools import cached_property

from .Period import Period
from .DataAcquisitionPlatform import DataAcquisitionPlatform
from .Universe import Universe
from .Forecast import Forecast
from .MarketData import  Market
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

    @property
    def lookback(self):
        return max(
            self.forecast.lookback,
            self.market.lookback,    # always a year regardless of given period 
            RC_LOOKBACK,
        )

    @cached_property
    def market(self):
        return  Market(
            data=get_data(self)
        )

    @cached_property
    def forecast_data(self):
        return self.forecast.get_forecast_data(self.market)

@memory.cache
def get_data(trading_sys_env):
    padded_period = trading_sys_env.period.padded(
        trading_sys_env.lookback
    ) 
    return asyncio.run(
        trading_sys_env.data_acquisition_platform.data_getter(
            trading_sys_env.universe.tickers, 
            padded_period.t0, 
            padded_period.tf
        )
    )

    

    