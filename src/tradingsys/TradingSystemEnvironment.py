from __future__ import annotations

from dataclasses import dataclass
from joblib import Memory 
import asyncio 
from functools import cached_property
from pathlib import Path 
import json 
import pandas as pd  
from dotenv import load_dotenv

load_dotenv()

from .Period import Period
from .Universe import Universe
from .Forecast import Forecast
from .Market import  Market, BDAYS_IN_YEAR
from .DataAcquisition import DataAcquisition
from .RobCarver import SCALAR_READY_LOOKBACK
from .MacroEcon import MacroEcon

LIVE = True
# LIVE = False
DEFAULT_PATH = Path(__file__).resolve().parent / 'tradingsysenv.json'
MEMORY_LOCATION = ".tradingsyscache"
HOLIDAY_CUSHION_FRAC = 0.05

memory = Memory(MEMORY_LOCATION, verbose=0)
if LIVE: memory.clear(warn=True)

@dataclass()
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

    @property
    def data_market(self) -> pd.DataFrame:
        return self.market.data.loc[
            self.period.to_slice()
        ]
    
    @property
    def data_macro_econ(self) -> pd.DataFrame:
        return self.macro_econ.data.loc[
            self.period.to_slice()
        ]
    
    @cached_property
    def data_forecast(self) -> pd.DataFrame:
        return self.forecast.get_forecast_data(self.market).loc[
            self.period.to_slice()
        ]

    @cached_property
    def market(self) -> Market:
        return  Market(
            data_getter=lambda:get_market_data(
                self.data_acquisition,
                self.period.padded(self.lookback),
                self.universe
            )
        )

    @cached_property
    def macro_econ(self) -> MacroEcon:
        return MacroEcon(
            data_getter=lambda:get_macro_econ_data(
                self.data_acquisition,
                self.period,
            )
        ) 

    @property
    def lookback(self) -> int:
        lookback = (
            self.forecast.signal_lookback 
            + SCALAR_READY_LOOKBACK
            # Pad look back generously for now
            + (2*BDAYS_IN_YEAR)
        )
        return lookback + (int(lookback*HOLIDAY_CUSHION_FRAC)+1)

    @staticmethod
    def load(path=DEFAULT_PATH) -> TradingSystemEnvironment:
        try:
            with open(path, "r", encoding="utf-8") as f:
                env_data = json.load(f)
            return TradingSystemEnvironment(**env_data)
        except FileNotFoundError as e:
            raise FileNotFoundError(f'Could not load trading system environment: {e}')
        except (TypeError, ValueError) as e:
            raise ValueError(f'Cannot initialize trading system environmnet: {e}')

@memory.cache
def get_market_data(data_acquisition, period, universe) -> pd.DataFrame:
    return asyncio.run(data_acquisition.market.data_getter(
            universe.tickers, 
            period.t0, 
            period.tf
        )
    )

@memory.cache 
def get_macro_econ_data(data_acquisition, period) -> pd.DataFrame:
    return asyncio.run(
        data_acquisition.macro_econ.data_getter(period.t0, period.tf)
    )