from __future__ import annotations

from dataclasses import dataclass
from joblib import Memory 
import asyncio 
from functools import cached_property

from .Period import Period
from .DataAcquisitionPlatform import DataAcquisitionPlatform
from .Universe import Universe
from .Forecast import Forecast
from .OHLCV import OHLCV

memory = Memory("cache", verbose=0)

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
        return self.forecast.lookback

    @cached_property
    def ohlcv(self):
        return OHLCV(
            data=get_data(self)
        )


@memory.cache
def get_data(trading_sys_env: TradingSystemEnvironment):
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

    

    
