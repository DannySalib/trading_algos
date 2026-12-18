from __future__ import annotations

from enum import StrEnum
from functools import cached_property

import pandas as pd

from .Signal import Signal
from .Market import Market
from .Solver import Solver
from .diversification import collapse_from_diversification

from .TradingSystemEnvironmentConstants import (
    FORECAST_AVG_ABS_VALUE,
    FORECAST_SCALAR_READY_LOOKBACK_DAYS,
    FORECAST_LIMIT
)

class ForecastType(StrEnum):
    RAW = "raw"
    COMBINED = "combined"


class Forecast:
    def __init__(
        self,
        signals: list[Signal],
        market: Market,
        solver: Solver,
    ):
        self._signals = signals
        self._market = market
        self._solver = solver

    def dump_data(self) -> pd.DataFrame:
        raw = self.raw.copy(deep=True)
        combined = self.combined.copy(deep=True)

        combined.columns = pd.MultiIndex.from_product([
            combined.columns,
            [ForecastType.COMBINED],
        ])

        return pd.concat(
            [raw, combined],
            axis=1,
        )

    @cached_property
    def raw(self) -> pd.DataFrame:
        """
        Robert Carver's forecast transformation from
        Systematic Trading.

        A trading rule produces a continuous signal.
        To turn it into a forecast:
            - Scale by volatility.
            - Average absolute forecast must be 10.
            - Clip to [-20, 20].
        """
        df = pd.concat(
            [s.data_getter(self._market) for s in self._signals],
            axis=1,
            verify_integrity=True,
        )

        signal_variations = df.columns.get_level_values(1)

        vola_df = pd.concat(
            {
                sv: self._market.volatility
                for sv in signal_variations
            },
            axis=1,
        ).swaplevel(0, 1, axis=1)

        df /= vola_df

        avg_abs = df.abs().expanding(FORECAST_SCALAR_READY_LOOKBACK_DAYS).mean()
        scalar = FORECAST_AVG_ABS_VALUE / avg_abs.where(avg_abs > 0)

        return (df * scalar).clip(-FORECAST_LIMIT, FORECAST_LIMIT)
    
    @cached_property
    def combined(self) -> pd.DataFrame:
        # Forecast diversification multiplier:
        # 1 / (w.T @ H @ w)
        w = self._solver.weights(self.raw)
        df = collapse_from_diversification(self.raw, w)
        return df.clip(-FORECAST_LIMIT, FORECAST_LIMIT)