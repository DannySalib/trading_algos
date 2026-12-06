from __future__ import annotations

from functools import cached_property

from .Signal import Signal
from .Market import  Market

import pandas as pd 

SCALAR_READY_LOOKBACK = 500
FORECAST_AVG_ABS_VALUE = 10
FORECAST_LIMIT = 20

class Forecast:

    def __init__(self, signals: list[Signal], market: Market):
        self._signals = signals
        self._market = market

    @cached_property
    def data(self):
        """ 
        Robert Carver's forecast transformation from his book:
            Systematic Trading 
        
        A trading rule produces a continuous value. I call this a signal.
        To turn it into a forecast:
            - scaled by volatility 
            - average of any forecast must be 10 
            - interval is [-20, 20] where 20 => strong sharpe performance 
        """
        df = pd.concat(
                [s.data_getter(self._market) for s in self._signals],
                axis=1,
                verify_integrity=True
            )
        
        signal_variations = df.columns.get_level_values(1)

        vola_df = pd.concat(
            {sv: self._market.volatility for sv in signal_variations},
            axis=1
        ).swaplevel(0, 1, axis=1)

        df /= vola_df

        avg_abs = df.abs().expanding(SCALAR_READY_LOOKBACK).mean()
        scalar = FORECAST_AVG_ABS_VALUE / avg_abs.where(avg_abs > 0)

        return (df * scalar).clip(-FORECAST_LIMIT, FORECAST_LIMIT)
