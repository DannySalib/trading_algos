
from functools import cached_property

import pandas as pd 

from .Forecast import Forecast, FORECAST_AVG_ABS_VALUE
from .Market import Market
from .Period import Period 

VOLATILITY_TARGET = 0.12 
MAX_LEVERAGE = 1 # no leverage 

class PositionSignal:
    def __init__(self, forecast: Forecast, market: Market, period: Period):
        self._forecast = forecast
        self._market   = market
        self._period   = period 
        
    @cached_property
    def data(self) -> pd.DataFrame:
        pos = self._period.during(self._forecast.data) / FORECAST_AVG_ABS_VALUE
        tickers = pos.columns.get_level_values(0)       # one entry per (signal, ticker) column
        vola = (
            self._period.during(
                self._market.volatility
            )
            .reindex(index=pos.index, columns=tickers)  # align dates, repeat each ticker's vol per signal
            .set_axis(pos.columns, axis=1)              # relabel to (signal, ticker) so ops line up
        )
        vola_adj = VOLATILITY_TARGET / vola
        return (pos * vola_adj).clip(-MAX_LEVERAGE, MAX_LEVERAGE)

    @cached_property
    def combined(self):
        ...