from __future__ import annotations

import pandas as pd 

from ..market_data import MarketData
from ..forecasting import Forecast

class Positions:
    def __init__(self, forecast: Forecast, vol_tgt_pct: int, market_data: MarketData):
        self._forecast = forecast
        self._vol_tgt_pct = vol_tgt_pct
        self._market_data = market_data

    @property
    def combined_df(self):
        p = self._forecast._period.to_slice()
        scale = self._forecast.combined_df / 10           # forecast / avg abs forecast target
        vol = self._market_data.volatility_data.loc[p]    
        vol_adj = (self._vol_tgt_pct / 100) / vol         # leverage needed to hit the vol target
        return scale * vol_adj                            # position as a fraction of capital (notional)

    @property
    def df(self) -> pd.DataFrame:
        scale = self._forecast.df / 10                # already sliced to the period
        tickers = scale.columns.get_level_values(1)    # one entry per (signal, ticker) column
        vol = (
            self._market_data.volatility_data
            .reindex(index=scale.index, columns=tickers)  # align dates, repeat each ticker's vol per signal
            .set_axis(scale.columns, axis=1)              # relabel to (signal, ticker) so ops line up
        )
        vol_adj = (self._vol_tgt_pct / 100) / vol
        return scale * vol_adj