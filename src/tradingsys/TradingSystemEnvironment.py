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
from .Position import Position
from .Portfolio import Portfolio
from .BusinessConstants import BDAYS_IN_YEAR    
from .BenchmarkTicker import BenchmarkTicker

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
        self.period = Period(**self.period)
        self.universe = Universe(**self.universe)
        self.market_daq_client = MarketDataAcquisitionClient(self.market_daq_client)
        self.macro_econ_daq_client = MacroEconDataAcquisitionClient(self.macro_econ_daq_client)
        self.signals = [Signal(**s) for s in self.signals]
        self.benchmark_ticker = BenchmarkTicker(self.benchmark_ticker)

    @cached_property
    def market(self) -> Market:
        return Market(
            self.market_daq_client,
            self.universe,
            self.period.padded(self.lookback),
            self.benchmark_ticker,
        )
    
    @cached_property
    def macro_econ(self) -> MacroEcon:
        return MacroEcon(
            self.macro_econ_daq_client,
            self.period.padded(lookback=BDAYS_IN_YEAR)
        )

    @cached_property
    def forecast(self) -> Forecast:
        return Forecast(
            self.signals,
            self.market,
        )

    @cached_property
    def position(self) -> Position:
        return Position(
            self.forecast,
            self.market,
            self.period,
        )

    @cached_property
    def portfolio(self) -> Portfolio:
        return Portfolio(
            self.market,
            self.position,
            self.period,
            self.benchmark_ticker,
        )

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
