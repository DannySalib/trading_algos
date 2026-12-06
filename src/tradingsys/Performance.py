

from .Market import Market
from .Position import Position
from .Period import Period

from functools import cached_property

import numpy as np 
import pandas as pd 

class Performance:
    def __init__(self, market: Market, position: Position, period: Period):
        self._market  = market 
        self._position = position
        self._period = period 

    @cached_property
    def returns(self):
        pit_pos = self._period.during(
            self._position.data.shift()
        )
        tickers = pit_pos.columns.get_level_values(0)
        ret = (
            self._period.during(
                (np.exp(self._market.log_return) - 1)
            )
            .reindex(index=pit_pos.index, columns=tickers)
            .set_axis(pit_pos.columns, axis=1)
        )
        return ret * pit_pos

    @cached_property
    def equity(self):
        return (1 + self.returns).cumprod()

    #TODO needs  transaction cost involved 
    