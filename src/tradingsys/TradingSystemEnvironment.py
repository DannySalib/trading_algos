from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
import json 
from dotenv import load_dotenv
from datetime import date
from typing import cast
import logging

load_dotenv()

import pandas as pd 

# from ._Portfolio import Portfolio
# from ._MacroEcon import MacroEcon, MacroEconDataAcquisitionClient
from .Period import Period
from .Universe import Universe
from .Forecast import Forecast
from .MarketStructure import Market, MarketDataAcquisitionClient
from .Signal import Signal
from .PositionSignal import PositionSignal
from .Benchmark import BenchmarkTicker
from .Solver import Solver, MinimumVarianceSolver
# from .ValidationModels import ConfigError
from .BacktestEnvironment import BacktestEnvironment
from .StateModels import TradeState
from .BrokerModels import AlpacaBroker, Broker

from .TradingSystemEnvironmentConstants import (
    HOLIDAY_CUSHION_FRAC,
    FORECAST_SCALAR_READY_LOOKBACK_DAYS,
    TRADING_SYSTEM_ENVIRONMENT_LOAD_DEFAULT_PATH,
) 

log = logging.getLogger(__name__)

@dataclass(frozen=True, eq=False)
class TradingSystemEnvironment:
    period: Period
    universe: Universe
    signals: tuple[Signal, ...]
    market_daq_client: MarketDataAcquisitionClient
    # macro_econ_daq_client: MacroEconDataAcquisitionClient
    benchmark_ticker: BenchmarkTicker
    backtest_environment: BacktestEnvironment

    
    @cached_property
    def market(self) -> Market:
        log.debug("Initializing Market")
        return Market(
            self.market_daq_client,
            self.get_tradeable_equities(),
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
        log.debug(f"Initializing Forecast with {len(self.signals)}"
                  f"and solver {str(self.solver)}")
        return Forecast(
            self.signals,
            self.market,
            self.solver,
        )

    @cached_property
    def position_signal(self) -> PositionSignal:
        log.debug("Initializing position")
        return PositionSignal(
            self.forecast,
            self.market,    # need access to market volatility 
            self.period,
            self.solver,
        )

    @cached_property
    def solver(self) -> Solver:
        return MinimumVarianceSolver(self.period.padded(self.lookback))

    @cached_property
    def broker(self) -> Broker:
        return AlpacaBroker()

    def get_tradeable_equities(self):
        tradeable, unavailable = self.broker.get_tradeable_equities(self.universe.tickers)
        if unavailable:
            log.info(f"Cannot trade on equities: {unavailable}")
        return tradeable

    @property
    def lookback(self) -> int:
        log.debug("Calculating lookback...")
        """Calendar days of history needed before period.t0 so nothing in the period is NaN."""
        bdays = (
            max([s.lookback for s in self.signals], default=0)
            + FORECAST_SCALAR_READY_LOOKBACK_DAYS
            + 2 * Solver.lookback  # forecast solver warm-up, then position solver warm-up
        )
        calendar_days = bdays * 7 / 5  # Period.padded counts calendar days TODO  fix this?
        lb = int(calendar_days * (1 + HOLIDAY_CUSHION_FRAC)) + 1
        log.debug(f"Trading System Environment lookback: {lb} days")
        return lb

    def simulate_equity(self) -> pd.Series:
        log.debug(f"Running backtest over period {str(self.period)}")
        def get_trade_state(ts: date) -> TradeState:
            key = pd.Timestamp(ts)
            return TradeState(
                ts=ts,
                pit_ohlcv=TradeState.create_lookback(self.market.ohlcv_data, ts),
                pit_volatility=TradeState.create_lookback(self.market.volatility, ts),
                position_signal=cast(pd.Series, self.position_signal.portfolio.loc[key]),
            )
        self.position_signal.portfolio  # compute before the backtest so its logs and timing stay separate
        return self.backtest_environment.simulate_equity(self.period, get_trade_state)

    @staticmethod
    def load(path=TRADING_SYSTEM_ENVIRONMENT_LOAD_DEFAULT_PATH, validate: bool = True) -> TradingSystemEnvironment:
        log.debug(f"Loading Trading System Environment with path: {str(path)} and {validate = }")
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
    
    @classmethod
    def from_config(cls, config: dict, *, source: str = "config", validate: bool = True) -> TradingSystemEnvironment:
        log.debug("Initializing Trading System Environment from JSON  configuration...")
        if validate:
            log.debug("Validating Trading System Environment Configeration...")
            from .ValidationModels import TradingSystemEnvironmentValidator, validate_config
            validate_config(TradingSystemEnvironmentValidator, config, source)  # once, for everything
            log.info("Config is valid: %s", source)
        env = cls(
            period                  = Period.from_config(config["period"], validate=False),
            universe                = Universe.from_config(config["universe"], validate=False),
            signals                 = tuple(Signal.from_config(s, validate=False) for s in config["signals"]),
            market_daq_client       = MarketDataAcquisitionClient.from_config(config["market_daq_client"], validate=False),
            benchmark_ticker        = BenchmarkTicker.from_config(config["benchmark_ticker"], validate=False),
            backtest_environment    = BacktestEnvironment.from_config(config["backtest"], validate=False),
            # macro_econ_daq_client=MacroEconDataAcquisitionClient.from_config(config["macro_econ_daq_client"], validate=not validate),
        )
        log.info("Loaded %s: %d tickers, %d signals, period %s",
                 source, len(env.universe.tickers), len(env.signals), env.period)
        return env
        

