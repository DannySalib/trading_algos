from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from pathlib import Path 
import json 
from dotenv import load_dotenv

load_dotenv()

from .Period import Period
from .Universe import Universe
from .Forecast import Forecast, SCALAR_READY_LOOKBACK
from .Market import  Market, MarketDataAcquisitionClient
from .MacroEcon import MacroEcon, MacroEconDataAcquisitionClient
from .Signal import Signal
from .PositionSignal import PositionSignal
from .Portfolio import Portfolio
from .util import BDAYS_IN_YEAR    
from .Benchmark import BenchmarkTicker
from .Solver import MinimumVarianceSolver
from .OrderManagementSystem import OrderManagementSystem
from .Portfolio import  Portfolio

DEFAULT_PATH = Path(__file__).resolve().parent / 'tradingsysenv.json'
HOLIDAY_CUSHION_FRAC = 0.05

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
            self.solver
        )

    @cached_property
    def position_signal(self) -> PositionSignal:
        return PositionSignal(
            self.forecast,
            self.market,    # need access to market volatility 
            self.period,
        )

    @cached_property
    def order_management_system(self) -> OrderManagementSystem:
        return OrderManagementSystem(
            self.position_signal,
            self.period
        )

    @cached_property
    def portfolio(self) -> Portfolio:
        return Portfolio(
            self.order_management_system,
        )

    @cached_property
    def solver(self): 
        return MinimumVarianceSolver()

    @property
    def lookback(self) -> int:
        signal_lookback = max([s.lookback for s in self.signals], default=0)
        lookback = (
            signal_lookback 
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
