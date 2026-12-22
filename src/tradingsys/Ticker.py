
from typing import Callable, cast 
from abc import ABC, abstractmethod
from datetime import date , timedelta
from decimal import Decimal
from dataclasses import replace 

import pandas as  pd 

from .TradeState import TradeState
from .OrderExecution import  Order, Side
from .Market import MarketLabel 
from .AccountState import AccountState 

class Ticker[T, R](ABC):
    @abstractmethod
    def on_tick(self, v: T) -> R: ... 

type positions = pd.Series

class PositionDecisionTicker(Ticker[positions, positions]):
    POSITION_INTERTIA = 0.10 

    def __init__(self):
        super().__init__()
        self._prev: pd.Series | None = None 
        self._cur: pd.Series  | None = None 

    def on_tick(self, v: pd.Series) -> pd.Series:
        if self._cur is None: self._cur = pd.Series(0.0, v.index, dtype=v.dtype)
        self._cur, self._prev = v, self._cur 
        delta = self._cur - self._prev 
        return delta[delta.abs() >= self.POSITION_INTERTIA]

class DateTicker(Ticker[None, date | None]):
    def __init__(self, t0: date, tf: date):
        super().__init__()
        self._cur = t0
        self._tf  = tf 

    def on_tick(self, v=None) -> date | None:
        if self._cur > self._tf: return  None
        cur = self._cur
        self._cur += timedelta(days=1)
        return cur
    
class TradeStateTicker(Ticker[date, TradeState | None]):
    def __init__(self, get_trade_state: Callable[[date], TradeState]):
        super().__init__()
        self._get_trade_state = get_trade_state 

    def on_tick(self, v: date) -> TradeState | None:
        try: return self._get_trade_state(v)
        except KeyError: return None 
        
class OrderTicker(Ticker[positions, list[Order]]):
    def  __init__(self):
        super().__init__()
        self._position_decision = PositionDecisionTicker()

    def on_tick(self, v: positions) -> list[Order]:
        pos = self._position_decision.on_tick(v)
        # pending orders 
        return [
            Order(
                cast(str, ticker),
                Decimal(abs(qty)),
                Side.BUY if qty > 0 else Side.SELL,
                ts=cast(date, v.name),
            )
            for ticker, qty in pos.items()
            if qty != 0
        ]

class OrderExecutionTicker(Ticker[positions, list[Order]]):
    def __init__(self):
        super().__init__()
        self._order_ticker = OrderTicker() 

    def on_tick(self, v: positions) -> list[Order]:
        # pretend  we send the orders off and they're all successfull
        execute = lambda _: True 
        orders = self._order_ticker.on_tick(v)
        orders[:] = [o for o in orders if execute(o)]
        return orders # successfull orders 

class PortfolioUpdateTicker(Ticker[TradeState, AccountState]):
    def  __init__(self, account_state: AccountState):
        super().__init__()
        self._order_execution_ticker = OrderExecutionTicker()
        self._cur = account_state

    def on_tick(self, v: TradeState) -> AccountState:        
        orders = self._order_execution_ticker.on_tick(v.position_signal)
        for o in orders:
            price = Decimal(v.ohlcv.loc[(o.symbol, MarketLabel.CLOSE)])
            delta = o.qty * price  
            self._cur.cash -= delta 
            self._cur.shares[o.symbol] += o.qty
            self._cur.nominal_value[o.symbol] = self._cur.shares[o.symbol] * self._cur.shares[o.symbol]

        return self._cur 
