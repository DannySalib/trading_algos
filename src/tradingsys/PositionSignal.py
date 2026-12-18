from enum import StrEnum
from functools import cached_property

import pandas as pd

from .Forecast import Forecast, ForecastType
from .Market import Market
from .Period import Period
from .Solver import Solver
from .diversification import get_diversification_multiplier

from .TradingSystemEnvironmentConstants import (
    FORECAST_AVG_ABS_VALUE,
    PORTFOLIO_MAX_LEVERAGE,
    PORTFOLIO_VOLATILITY_TARGET,
)


class PositionSignalType(StrEnum):
    COMBINED = "combined"
    PORTFOLIO = "portfolio"

class PositionSignal:
    def __init__(
        self,
        forecast: Forecast,
        market: Market,
        period: Period,
        solver: Solver,
    ):
        self.forecast = forecast
        self.market   = market
        self.period   = period
        self.solver   = solver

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

    # @cached_property
    # def portfolio(self) -> pd.DataFrame:
    #     positions = self._combined_full_history
    #     df = positions.copy(deep=False)
    #     df.columns = pd.MultiIndex.from_product([["header"], positions.columns])

    #     w = self.solver.weights(two_lvl_col_df=df)
    #     w.columns = positions.columns

    #     dm = get_diversification_multiplier(positions, w)
    #     out = (positions * w).mul(dm, axis=0)
    #     return self.period.during(out).clip(-PORTFOLIO_MAX_LEVERAGE, PORTFOLIO_MAX_LEVERAGE)

    @cached_property
    def portfolio(self) -> pd.DataFrame:
        positions = self._combined_full_history

        # P&L of each ticker's own strategy: yesterday's position x today's return
        returns = self.period.pit(positions) * self.market.simple_return.reindex_like(positions)

        df = returns.copy()
        df.columns = pd.MultiIndex.from_product([["header"], returns.columns])

        w = self.solver.weights(two_lvl_col_df=df)
        w.columns = returns.columns

        dm = get_diversification_multiplier(returns, w)
        out = (positions * w).mul(dm, axis=0)
        return self.period.during(out).clip(-PORTFOLIO_MAX_LEVERAGE, PORTFOLIO_MAX_LEVERAGE)
    def _to_positions(self, forecast: pd.DataFrame) -> pd.DataFrame:
        pos = forecast / FORECAST_AVG_ABS_VALUE          # no period.during here any more
        tickers = pos.columns.get_level_values(0)
        vola = (
            self.market.volatility                       # nor here
            .reindex(index=pos.index, columns=tickers)
            .set_axis(pos.columns, axis=1)
        )
        return (pos * (PORTFOLIO_VOLATILITY_TARGET / vola)).clip(-PORTFOLIO_MAX_LEVERAGE, PORTFOLIO_MAX_LEVERAGE)