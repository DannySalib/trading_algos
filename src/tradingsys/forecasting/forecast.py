from __future__ import annotations

import logging
from functools import cached_property

import pandas as pd
import numpy as np 

from ..models.period_model import PeriodModel
from ..market_data.market_data import MarketData
from .signal import Signal
from .solvers import Solver

logger = logging.getLogger(__name__)

# TODO configure these
AVG_ABS_MIN_PERIOD = 500
FORECAST_LIMIT = 20
LAG_DAYS = 1
MAX_FDM = 2.5

class Forecast:
    def __init__(self, 
                 market_data: MarketData, 
                 signals: list[Signal],
                 solver: Solver,
                 period: PeriodModel):

        self._market_data = market_data
        self._signals = signals
        self._solver = solver 
        self._period = period

    @property
    def solver_period(self) -> PeriodModel:
        p = self._period
        idx = self._df.index
        start = idx.searchsorted(pd.Timestamp(p.t0))
        pos = start - self._solver.warmup_rows
        if pos < 0:
            raise ValueError(f"Only {start} rows before {p.t0}; solver needs {self._solver.warmup_rows}")
        return PeriodModel(t0=idx[pos].date(), tf=p.tf)

    @cached_property
    def _df(self) -> pd.DataFrame:
        logger.info("Computing %d forecasts", len(self._signals))
        vol = self._market_data.volatility_data
        df = pd.concat(
            {
                f.name: f.create_raw_signal(**{k: self._market_data.get(k) for k in f.data_needs}).div(vol)
                for f in self._signals
            },
            axis=1,
        )

        avg_abs = df.abs().expanding(AVG_ABS_MIN_PERIOD).mean()
        scalar = 10 / avg_abs.where(avg_abs > 0)
        scaled = (df * scalar).clip(-FORECAST_LIMIT, FORECAST_LIMIT)
        return scaled.shift(LAG_DAYS)

    @property
    def df(self) -> pd.DataFrame:
        return self._df.loc[self._period.to_slice()]

    @cached_property
    def solver_weights(self) -> pd.DataFrame:
        w: pd.DataFrame = self._solver.weights(
            forecast_df=self._df.loc[self.solver_period.to_slice()]
        )
        w = w.reindex(self.df.index).ffill()
        if w.index[0] != self.df.index[0]:
            raise RuntimeError(
                f"Weights start {w.index[0]} but forecasts start {self.df.index[0]}"
            )
        # handle nans 
        w = w.where(self.df.notna(), 0.0)
        # rescale after handling nans 
        totals = w.T.groupby(level=1).transform("sum").T
        w = w.div(totals.where(totals > 0))
        return w

    @cached_property
    def combined_df(self) -> pd.DataFrame:
        f = self.df
        w = self.solver_weights # handles nans 
        # calculate forecast diversification multiplier = 1 / w^T H w where H is correlation matrix 
        tickers = f.columns.get_level_values(1).unique()
        fdm = pd.concat(
            {t: self._fdm(
                f.xs(t,axis=1,level=1), w.xs(t, axis=1,level=1))
                for t in tickers},
            axis=1
        )
        raw = (f.fillna(0) * w).T.groupby(level=1).sum(min_count=1).T
        return (raw * fdm).clip(-FORECAST_LIMIT, FORECAST_LIMIT)

    @staticmethod
    def _fdm(f: pd.DataFrame, w: pd.DataFrame, max_fdm: float = MAX_FDM) -> pd.Series:
        """Time-varying FDM for one ticker. f, w: time x rule variations."""
        H = f.corr().fillna(0).clip(lower=0).to_numpy().copy()
        np.fill_diagonal(H, 1.0)
        W = w.fillna(0).to_numpy()
        var = ((W @ H) * W).sum(axis=1) # w'Hw per date
        mult = 1.0 / np.sqrt(np.where(var > 0, var, np.nan))
        return pd.Series(mult, index=f.index).clip(1.0, max_fdm).fillna(1.0)

    # @cached_property
    # def combined_df(self) -> pd.DataFrame:
    #     df = self.df * self.solver_weights
    #     tickers = df.columns.get_level_values(1).unique()
    #     ticker_dfs = map(lambda t: df.xs(t, level=1, axis=1), tickers)
    #     df = pd.concat([d.sum(axis=1) for d in ticker_dfs], axis=1, keys=tickers)
    #     df = df.sort_index().loc[self._period.to_slice()]
    #     # rescale with diversification multiplier 
        
    #     return df