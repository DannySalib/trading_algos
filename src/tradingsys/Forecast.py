from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .Signal import Signal
from .Market import  Market
from .RobCarver import rc_forecast_transform

import pandas as pd 

@dataclass
class Forecast:
    signals: list[Signal]

    def __post_init__(self):
        self.signals = [Signal(**s) for s in self.signals]

    @property
    def signal_lookback(self) -> int:
        return max([s.lookback for s in self.signals], default=0)

    @property
    def data_getter(self) -> Callable[[Market], pd.DataFrame]:
        def getter(market: Market):
            return pd.concat(
                [s.data_getter(market) for s in self.signals],
                axis=1,
                verify_integrity=True
            )
        return getter
        
    def get_forecast_data(self, market:  Market) -> pd.DataFrame:
        return rc_forecast_transform(self.data_getter, market)