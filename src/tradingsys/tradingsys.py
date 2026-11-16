from __future__ import annotations

import logging
from functools import cached_property

from .config import load_env
from .models import SysEnvModel
from .models.period_model import PeriodModel

from .forecasting import (
    Forecast,
    construct_signals,
    construct_solver,
    AVG_ABS_MIN_PERIOD,
    LAG_DAYS,
)

from .market_data import (
    MarketData,
    construct_data_acquisition_client,
    get_universe_tickers,
    construct_data_process, 
    DataProcess,
    VOL_SPAN,
)

from .positions.positions import Positions

logger = logging.getLogger(__name__)

# TODO configure these
HOLIDAY_CUSHION_FRAC = 0.05

class TradingSys:
    def __init__(self, env: SysEnvModel | None = None):
        self._env = env or load_env()

    @property
    def env(self):
        return self._env

    ##### Components 
    @cached_property
    def market_data(self):
        return MarketData(
            self.daq_client,
            self.tickers,
            self.padded_period,
            self.data_processes
        )
    
    @cached_property
    def forecast(self):
        return Forecast(
            self.market_data,
            self.signals,
            self.solver,
            self._env.market_data.period,
        )

    @cached_property
    def position(self):
        return Positions(
            self.forecast,
            self._env.position.target_volatility_pct,
            self.market_data,
        )

    ##### Helpers 
    ### Market Data Helpers 
    @cached_property
    def daq_client(self):
        return construct_data_acquisition_client(self._env.market_data.data_acquisition.platform)
    
    @cached_property
    def tickers(self) -> list[str]:
        return get_universe_tickers(self._env.market_data.universe)
    
    @cached_property
    def data_processes(self) -> list[DataProcess]:
        return construct_data_process(self._env.market_data.data_process)
    
    @cached_property
    def padded_period(self) -> PeriodModel:
        p = self._env.market_data.period
        t0 = p.decremented_date(p.t0,  self.warmup_rows)
        logger.info("Padded period %s to %s (%d warmup rows)", t0, p.tf, self.warmup_rows)
        return PeriodModel(t0=t0, tf=p.tf)
    
    @cached_property
    def warmup_rows(self) -> int:
        signal_rows = max((s.warmup_rows for s in self._env.forecast.signals), default=0)
        scalar_ready = max(signal_rows, VOL_SPAN) + AVG_ABS_MIN_PERIOD - 1
        base = scalar_ready + self.solver.warmup_rows + LAG_DAYS
        return base + (int(base*HOLIDAY_CUSHION_FRAC)+1)

    ### Forecast Helpers 
    @cached_property
    def signals(self):
        return construct_signals(self._env.forecast.signals)

    @cached_property
    def solver(self):
        return construct_solver(self._env.forecast.forecast_combine)

    @property
    def forecast_period(self):
        return self._env.market_data.period
