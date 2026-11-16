from __future__ import annotations

import pandas as pd 

from ..market_data import MarketData
from ..forecasting import Forecast

MAX_LEVERAGE = 1 # no leverage 

class Positions:
    def __init__(self, forecast: Forecast, vol_tgt_pct: int, market_data: MarketData):
        self._forecast = forecast
        self._vol_tgt_pct = vol_tgt_pct
        self._market_data = market_data
        self._p = self._forecast._period.to_slice()

    @property
    def combined_df(self):
        return self._position(
            self._forecast.combined_df, 
            self._market_data.volatility_data
        )

    @property
    def df(self) -> pd.DataFrame:
        f = self._forecast.df
        tickers = f.columns.get_level_values(1)    # one entry per (signal, ticker) column
        v = (
            self._market_data.volatility_data
            .reindex(index=f.index, columns=tickers)  # align dates, repeat each ticker's vol per signal
            .set_axis(f.columns, axis=1)              # relabel to (signal, ticker) so ops line up
        )
        return self._position(f, v)

    def _position(self, f: pd.DataFrame, v: pd.DataFrame):
        f = f.loc[self._p]
        v = v.loc[self._p]
        v_adj = (self._vol_tgt_pct / 100) / v
        return ((f / 10) * v_adj).clip(-MAX_LEVERAGE, MAX_LEVERAGE)