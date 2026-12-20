from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
import json 
from dotenv import load_dotenv
from typing import  Generator
from datetime import datetime 
load_dotenv()

import pandas as pd 

from .Period import Period
from .Universe import Universe
from .Forecast import Forecast
from .Market import  Market, MarketDataAcquisitionClient
# from ._MacroEcon import MacroEcon, MacroEconDataAcquisitionClient
from .Signal import Signal
from .PositionSignal import PositionSignal
# from ._Portfolio import Portfolio
from .Benchmark import BenchmarkTicker
from .Solver import Solver, MinimumVarianceSolver
from .ValidationModels import ConfigError
from .Backtest import Backtest, BacktestAccount
from .Fee import Fee

from .TradingSystemEnvironmentConstants import (
    HOLIDAY_CUSHION_FRAC,
    FORECAST_SCALAR_READY_LOOKBACK_DAYS,
    TRADING_SYSTEM_ENVIRONMENT_LOAD_DEFAULT_PATH,
) 

@dataclass(frozen=True, eq=False)
class TradingSystemEnvironment:
    period: Period
    universe: Universe
    signals: tuple[Signal, ...]
    market_daq_client: MarketDataAcquisitionClient
    # macro_econ_daq_client: MacroEconDataAcquisitionClient
    benchmark_ticker: BenchmarkTicker
    backtest: Backtest
    fees: tuple[Fee, ...]

    @classmethod
    def from_config(cls, config: dict, *, source: str = "config", validate: bool = True) -> TradingSystemEnvironment:
        if validate:
            from .ValidationModels import TradingSystemEnvironmentValidator, validate_config
            validate_config(TradingSystemEnvironmentValidator, config, source)  # once, for everything
        return cls(
            period=Period.from_config(config["period"], validate=False),
            universe=Universe.from_config(config["universe"], validate=False),
            signals=tuple(Signal.from_config(s, validate=False) for s in config["signals"]),
            market_daq_client=MarketDataAcquisitionClient.from_config(config["market_daq_client"], validate=False),
            # macro_econ_daq_client=MacroEconDataAcquisitionClient.from_config(config["macro_econ_daq_client"], validate=not validate),
            benchmark_ticker=BenchmarkTicker.from_config(config["benchmark_ticker"], validate=False),
            backtest=Backtest.from_config(config["backtest"], validate=False),
            fees=tuple(Fee.from_config(f, validate=False) for f in config["fees"])
        )
    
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
    # def portfolio(self) -> Portfolio:
    #     return Portfolio(
    #         self.order_management_system,
    #     )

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
    def load(path=TRADING_SYSTEM_ENVIRONMENT_LOAD_DEFAULT_PATH, validate: bool = True) -> TradingSystemEnvironment:
        try:
            with open(path, "r", encoding="utf-8") as f:
                config = json.load(f)
            return TradingSystemEnvironment.from_config(config, source=str(path), validate=validate)
        except FileNotFoundError as e:
            raise FileNotFoundError(f'Could not load trading system environment: {e}')
        # except json.JSONDecodeError as e:
        #     raise ConfigError(f'{path} is not valid json: {e}') from None
        # except ConfigError:
        #     raise  # already says exactly what is wrong and where
        except (TypeError, ValueError) as e:
            raise ValueError(f'Cannot initialize trading system environmnet: {e}')        
        
@dataclass(frozen=True, slots=True)
class TradeSystemState:
    ts: datetime 
    ohlcv: pd.Series
    portfolio_position_signal: pd.Series

