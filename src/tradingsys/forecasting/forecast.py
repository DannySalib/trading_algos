from __future__ import annotations

import logging
from functools import cached_property

import pandas as pd

from ..models.period_model import PeriodModel
from ..market_data.market_data import MarketData
from .signal import Signal
from .solvers import Solver

from . import (
    signal, 
    solvers
)

logger = logging.getLogger(__name__)

# TODO configure these
AVG_ABS_MIN_PERIOD = 500
FORECAST_LIMIT = 20
LAG_DAYS = 1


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
        w = self._solver.weights(
            forecast_df=self._df.loc[self.solver_period.to_slice()]
        )
        w = w.reindex(self.df.index).ffill()
        if w.index[0] != self.df.index[0]:
            raise RuntimeError(
                f"Weights start {w.index[0]} but forecasts start {self.df.index[0]}"
            )
        return w

    @cached_property
    def combined_df(self) -> pd.DataFrame:
        df = self.df * self.solver_weights
        tickers = df.columns.get_level_values(1).unique()
        ticker_dfs = map(lambda t: df.xs(t, level=1, axis=1), tickers)
        df = pd.concat([d.sum(axis=1) for d in ticker_dfs], axis=1, keys=tickers)
        return df.sort_index().loc[self._period.to_slice()]
