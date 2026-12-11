
from functools import cached_property

from .OrderManagementSystem import OrderManagementSystem
from .Market import Market 
from .Period import Period
from .PositionSignal import PositionSignal
from . import util

import numpy as np 

ONE_WAY_BPS = 2.0

class Portfolio:
    def __init__(self,
                 order_management_sys: OrderManagementSystem,
                 market: Market,
                 period: Period,
                 ):

        self._period = period 
        self._market  = market 
        self._order_management_sys = order_management_sys

    # TODO fix all this 
    # trade system cant look at position signal 
    # it needs to look at the outcomes of our trades         
    @cached_property
    def simple_return(self):
        pit_pos = util.pipe(
            self._posittion_signal.data,
            self._period.during,
            self._period.pit
        )
        
        tickers = pit_pos.columns.get_level_values(0)
        return (
            self._period.during(self._market.simple_return)
            .reindex(index=pit_pos.index, columns=tickers)
            .set_axis(pit_pos.columns, axis=1)
            * pit_pos
        )

    @cached_property
    def log_return(self):
        return np.log(1 + self.simple_return)

    @cached_property
    def traded(self):
        orders = self._order_management_sys.orders
        return (orders * (1 + self.simple_return)).abs() 

    @cached_property
    def turnover(self):
        return self.traded / 2

    #TODO a more sophisticated, accurate way of applying transaction costs
    @cached_property
    def costs(self):
        return self.traded * (ONE_WAY_BPS / 1e4)
    
    @cached_property
    def net_returns(self):
        return self.simple_return.sub(self.costs)

    @cached_property
    def equity(self):
        return util.equity(self.net_returns)

    