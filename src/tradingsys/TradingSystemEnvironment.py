from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
import json 
from dotenv import load_dotenv
from typing import  Generator
from datetime import datetime 
load_dotenv()

import pandas as pd 
from pydantic import BaseModel

from .Period import Period
from .Universe import Universe
from .Forecast import Forecast
from .Market import  Market, MarketDataAcquisitionClient
from .MacroEcon import MacroEcon, MacroEconDataAcquisitionClient
from .Signal import Signal
from .PositionSignal import PositionSignal
# from ._Portfolio import Portfolio
from .Benchmark import BenchmarkTicker
from .Solver import Solver, MinimumVarianceSolver
# from ._OrderManagementSystem import OrderManagementSystem
from .ValidationModels import ConfigError, TradingSystemEnvironmentValidator, validate_config

from .TradingSystemEnvironmentConstants import (
    HOLIDAY_CUSHION_FRAC,
    FORECAST_SCALAR_READY_LOOKBACK_DAYS,
    TRADING_SYSTEM_ENVIRONMENT_LOAD_DEFAULT_PATH,
    BDAYS_IN_YEAR
) 


@dataclass
class TradingSystemEnvironment:
    period: Period
    universe: Universe
    signals: list[Signal]
    market_daq_client: MarketDataAcquisitionClient
    macro_econ_daq_client: MacroEconDataAcquisitionClient
    benchmark_ticker: BenchmarkTicker 

    def __post_init__(self):
        if isinstance(self.period, dict):
            self.period = Period(**self.period)
        
        if isinstance(self.universe, dict):
            self.universe = Universe(**self.universe)

        self.market_daq_client = MarketDataAcquisitionClient(self.market_daq_client)
        self.macro_econ_daq_client = MacroEconDataAcquisitionClient(self.macro_econ_daq_client)
        self.signals = [
            Signal(**s) if isinstance(s, dict) else s 
            for s in self.signals
        ]
        self.benchmark_ticker = BenchmarkTicker(self.benchmark_ticker)

    @cached_property
    def market(self) -> Market:
        return Market(
            self.market_daq_client,
            self.universe,
            self.period.padded(self.lookback),
            self.benchmark_ticker,
        )
    
    # @cached_property
    # def macro_econ(self) -> MacroEcon:
    #     return MacroEcon(
    #         self.macro_econ_daq_client,
    #         self.period.padded(lookback=BDAYS_IN_YEAR)
    #     )
    

    @cached_property
    def forecast(self) -> Forecast:
        return Forecast(
            self.signals,
            self.market,
            self.solver,
        )

    @cached_property
    def position_signal(self) -> PositionSignal:
        return PositionSignal(
            self.forecast,
            self.market,    # need access to market volatility 
            self.period,
            self.solver,
        )

    # @cached_property
    # def order_management_system(self) -> OrderManagementSystem:
    #     return OrderManagementSystem(
    #         self.position_signal,
    #         self.period
    #     )

    # @cached_property
    # def portfolio(self) -> Portfolio:
    #     return Portfolio(
    #         self.order_management_system,
    #     )

    # @cached_property
    # def solver(self): 
    #     return MinimumVarianceSolver()

    @cached_property
    def solver(self) -> Solver:
        return MinimumVarianceSolver(self.period.padded(self.lookback))

    @property
    def lookback(self) -> int:
        """Calendar days of history needed before period.t0 so nothing in the period is NaN."""
        bdays = (
            max([s.lookback for s in self.signals], default=0)
            + FORECAST_SCALAR_READY_LOOKBACK_DAYS
            + 2 * Solver.lookback  # forecast solver warm-up, then position solver warm-up
        )
        calendar_days = bdays * 7 / 5  # Period.padded counts calendar days TODO  fix this?
        return int(calendar_days * (1 + HOLIDAY_CUSHION_FRAC)) + 1

    # @property
    # def lookback(self) -> int:
    #     signal_lookback = max([s.lookback for s in self.signals], default=0)
    #     lookback = (
    #         signal_lookback 
    #         + FORECAST_SCALAR_READY_LOOKBACK_DAYS
    #         # Pad look back generously for now
    #         + (2*BDAYS_IN_YEAR)
    #     )
        return lookback + (int(lookback*HOLIDAY_CUSHION_FRAC)+1)

    def to_state(self) -> Generator[TradeSystemState]:
        for ts in pd.date_range(
            start=self.period.t0,
            end=self.period.tf,
            freq='D'
        ):
            yield TradeSystemState(
                ts=ts,
                ohlcv=self.market.ohlcv_data.loc[ts],
                portfolio_position_signal=self.position_signal.portfolio.loc[ts]
            )

    @staticmethod
    def load(path=TRADING_SYSTEM_ENVIRONMENT_LOAD_DEFAULT_PATH) -> TradingSystemEnvironment:
        try:
            with open(path, "r", encoding="utf-8") as f:
                env_data = json.load(f)
            validate_config(TradingSystemEnvironmentValidator, env_data, source=str(path))
            return TradingSystemEnvironment(**env_data)
        except FileNotFoundError as e:
            raise FileNotFoundError(f'Could not load trading system environment: {e}')
        except json.JSONDecodeError as e:
            raise ConfigError(f'{path} is not valid json: {e}') from None
        except ConfigError:
            raise  # already says exactly what is wrong and where
        except (TypeError, ValueError) as e:
            raise ValueError(f'Cannot initialize trading system environmnet: {e}')        
        
@dataclass(frozen=True, slots=True)
class TradeSystemState:
    ts: datetime 
    ohlcv: pd.Series
    portfolio_position_signal: pd.Series

