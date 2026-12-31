from dataclasses import dataclass
from enum import StrEnum
from functools import cached_property
import logging

import pandas as pd

from . import util
from .Forecast import Forecast, ForecastType
from .MarketStructure.Market import Market
from .Period import Period
from .Solver import Solver
from .diversification import get_diversification_multiplier

from .TradingSystemEnvironmentConstants import (
    FORECAST_AVG_ABS_VALUE,
    PORTFOLIO_MAX_LEVERAGE,
    PORTFOLIO_VOLATILITY_TARGET,
)


log = logging.getLogger(__name__)

class PositionSignalType(StrEnum):
    COMBINED = "combined"
    PORTFOLIO = "portfolio"

@dataclass(frozen=True, eq=False)
class PositionSignal:
    forecast: Forecast
    market: Market
    period: Period
    solver: Solver

    def dump_data(self) -> pd.DataFrame:
        combined = self.combined.copy()
        combined.columns = pd.MultiIndex.from_product([
            combined.columns,
            [PositionSignalType.COMBINED],
        ])

        portfolio = self.portfolio.copy()
        portfolio.columns = pd.MultiIndex.from_product([
            portfolio.columns,
            [PositionSignalType.PORTFOLIO],
        ])

        return pd.concat(
            [self.raw, combined, portfolio],
            axis=1,
        )
    @cached_property
    def raw(self):
        return self.period.during(self._to_positions(self.forecast.raw))

    @cached_property
    def combined(self):
        return self.period.during(self._combined_full_history)

    @cached_property
    def _combined_full_history(self):
        # the portfolio solver needs the history from before period.t0 to train on
        return self._to_positions(self.forecast.combined)

    @cached_property
    def portfolio(self) -> pd.DataFrame:
        positions = self._combined_full_history

        with util.stage(log, "Portfolio positions"):
            # P&L of each ticker's own strategy: yesterday's position x today's return
            returns = self.period.pit(positions) * self.market.simple_return.reindex_like(positions)

            df = returns.copy()
            df.columns = pd.MultiIndex.from_product([["header"], returns.columns])

            w = self.solver.weights(two_lvl_col_df=df)
            w.columns = returns.columns

            dm = get_diversification_multiplier(returns, w)
            out = (positions * w).mul(dm, axis=0)
            out = self.period.during(out).clip(-PORTFOLIO_MAX_LEVERAGE, PORTFOLIO_MAX_LEVERAGE)
        log.info("Portfolio positions: average gross exposure %.2f",
                 out.abs().sum(axis=1).mean())
        return out
        
    def _to_positions(self, forecast: pd.DataFrame) -> pd.DataFrame:
        pos = forecast / FORECAST_AVG_ABS_VALUE          # no period.during here any more
        tickers = pos.columns.get_level_values(0)
        vola = (
            self.market.volatility                       # nor here
            .reindex(index=pos.index, columns=tickers)
            .set_axis(pos.columns, axis=1)
        )
        return (pos * (PORTFOLIO_VOLATILITY_TARGET / vola)).clip(-PORTFOLIO_MAX_LEVERAGE, PORTFOLIO_MAX_LEVERAGE)