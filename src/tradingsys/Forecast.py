from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import logging
from functools import cached_property

import pandas as pd

from . import util
from .Signal import Signal
from .MarketStructure.Market import Market
from .Solver import Solver
from .diversification import collapse_from_diversification

from .TradingSystemEnvironmentConstants import (
    FORECAST_AVG_ABS_VALUE,
    FORECAST_SCALAR_READY_LOOKBACK_DAYS,
    FORECAST_LIMIT
)

log = logging.getLogger(__name__)

class ForecastType(StrEnum):
    RAW = "raw"
    COMBINED = "combined"


@dataclass(frozen=True, eq=False)
class Forecast:
    signals: tuple[Signal, ...]
    market: Market
    solver: Solver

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
        self.market.volatility  # load market data first, so it is timed on its own
        with util.stage(log, f"Raw forecasts from {len(self.signals)} signals"):
            df = pd.concat(
                [s.data_getter(self.market) for s in self.signals],
                axis=1,
                verify_integrity=True,
            )

            signal_variations = df.columns.get_level_values(1)

            vola_df = pd.concat(
                {
                    sv: self.market.volatility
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
        raw = self.raw
        with util.stage(log, "Combining forecasts"):
            w = self.solver.weights(raw)
            df = collapse_from_diversification(raw, w).clip(-FORECAST_LIMIT, FORECAST_LIMIT)
        log.info("Combined forecast: average strength %.1f (target %d)",
                 df.abs().stack().mean(), FORECAST_AVG_ABS_VALUE)
        return df