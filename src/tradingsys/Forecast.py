from __future__ import annotations

from dataclasses import dataclass
from .Signal import Signal
from .OHLCV import OHLCV
import pandas as pd 

@dataclass
class Forecast:
    signals: list[Signal]

    def __post_init__(self):
        self.signals = [Signal(**s) for s in self.signals]

    @property
    def lookback(self):
        return max([s.lookback for s in self.signals], default=0)

    @property
    def data_getter(self):
        getters = [s.data_getter for s in self.signals]
        return lambda ohlcv: pd.concat(getter(ohlcv) for getter in getters)

    def forecast_data(self, ohlcv: OHLCV):
        data = self.data_getter(ohlcv)
        # TODO follow robcover conventions 
