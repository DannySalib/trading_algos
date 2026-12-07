


from .Market import Market
from .Position import Position
from .Period import Period
from .BenchmarkTicker import BenchmarkTicker

from dataclasses import dataclass
from functools import cached_property

import numpy as np 
import pandas as pd 

ONE_WAY_BPS = 2.0

class Portfolio:
    def __init__(self, 
                 market: Market, 
                 position: Position, 
                 period: Period,
                 benchmark_ticker: BenchmarkTicker
        ):
        self._market  = market 
        self._position = position
        self._period = period 
        self.benchmark_ticker = benchmark_ticker

    @cached_property
    def during(self):
        return During(
            position = self._period.during(self._position.data),
            returns  = self._period.during(np.exp(self._market.log_return) - 1)
        )

    @cached_property
    def simple_returns(self):
        pit_pos = self.during.position.shift()
        tickers = pit_pos.columns.get_level_values(0)
        return (
            self.during.returns
            .reindex(index=pit_pos.index, columns=tickers)
            .set_axis(pit_pos.columns, axis=1)
            * pit_pos
        )

    @cached_property
    def traded(self):
        pos = self.during.position
        return (pos - pos.shift() * (1 + self.simple_returns)).abs() 

    @cached_property
    def turnover(self):
        return self.traded / 2

    #TODO a more sophisticated, accurate way of applying transaction costs
    @cached_property
    def costs(self):
        return self.traded * (ONE_WAY_BPS / 1e4)
    
    # @property
    # def turnover(self):
    #     trades = self.during.position.diff().abs()
    #     return trades / 2

    @cached_property
    def net_returns(self):
        return self.simple_returns.sub(self.costs)

    @cached_property
    def equity(self):
        return (1 + self.net_returns).cumprod()

    
@dataclass 
class During:
    position: pd.DataFrame
    returns: pd.DataFrame
