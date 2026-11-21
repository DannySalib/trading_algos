from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .Signal import Signal
from .MarketData import  Market
from .RobCarver import rc_forecast_transform

import pandas as pd 

@dataclass
class Forecast:
    signals: list[Signal]

    def __post_init__(self):
        self.signals = [Signal(**s) for s in self.signals]

    @property
    def lookback(self) -> int:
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
        rc_forecast_transform(self.data_getter, market)
        # TODO follow robcover conventions 

    # @cached_property
    # def _df(self) -> pd.DataFrame:
    #     logger.info("Computing %d forecasts", len(self._signals))
    #     vol = self._market.volatility_data
    #     df = pd.concat(
    #         {
    #             f.name: f.create_raw_signal(**{k: self._market.get(k) for k in f.data_needs}).div(vol)
    #             for f in self._signals
    #         },
    #         axis=1,
    #     )

    #     avg_abs = df.abs().expanding(AVG_ABS_MIN_PERIOD).mean()
    #     scalar = 10 / avg_abs.where(avg_abs > 0)
    #     scaled = (df * scalar).clip(-FORECAST_LIMIT, FORECAST_LIMIT)
    #     return scaled.shift(LAG_DAYS)

