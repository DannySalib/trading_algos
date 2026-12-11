from __future__ import annotations

from functools import cached_property

from dataclasses import dataclass
from .Signal import Signal
from .Market import  Market
from .Solver import Solver

import pandas as pd 
import numpy as np 

SCALAR_READY_LOOKBACK = 500
FORECAST_AVG_ABS_VALUE = 10
FORECAST_LIMIT = 20
MAX_FDM = 2.5

class Forecast:

    def __init__(self, 
                 signals: list[Signal], 
                 market: Market,
                 solver: Solver
        ):
        self._signals = signals
        self._market = market
        self._solver = solver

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

    @cached_property
    def combined(self):
        w = self._solver.weights(self.data)
        
        # calculate forecast diversification multiplier = 1 / w^T H w where H is correlation matrix 
        tickers = self.data.columns.get_level_values(1).unique()
        fdm = pd.concat({
            t: self.forecast_diversification_multiplier(
                self.data.xs(t,axis=1,level=1), w.xs(t, axis=1,level=1)
            )
            for t in tickers
        }, axis=1)

        raw = (f.fillna(0) * w).T.groupby(level=1).sum(min_count=1).T
        return (raw * fdm).clip(-FORECAST_LIMIT, FORECAST_LIMIT)

""" 
Why Blending Rules Shrinks the Forecast
• Diversification dampens variance: 
    Each individual trading rule is scaled so its average absolute forecast is 10 (typically capped at ±20). 
    When you take a weighted average of multiple rules that aren't perfectly correlated, their disagreement 
    cancels out noise and shrinks the spread of the combined forecast.
• Position sizing gets too small: 
    If you don't scale the combined forecast back up, your position sizes will systematically be smaller 
    than your intended risk budget.
• Consistency across instruments: 
    Different instruments can have different correlation structures between rules, so without a multiplier, 
    combined forecasts behave inconsistently across markets.
"""
def forecast_diversification_multiplier(f: pd.DataFrame, w: pd.DataFrame, max_fdm: float = MAX_FDM) -> pd.Series:
    """Time-varying FDM for one ticker. f, w: time x rule variations."""
    H = f.corr().fillna(0).clip(lower=0).to_numpy().copy()
    np.fill_diagonal(H, 1.0)
    W = w.fillna(0).to_numpy()
    var = ((W @ H) * W).sum(axis=1) # w'Hw per date
    mult = 1.0 / np.sqrt(np.where(var > 0, var, np.nan))
    return pd.Series(mult, index=f.index).clip(1.0, max_fdm).fillna(1.0)