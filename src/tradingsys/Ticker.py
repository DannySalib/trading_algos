from typing import Callable, cast 
from abc import ABC, abstractmethod
from datetime import date , timedelta
from decimal import Decimal
from dataclasses import replace 

import pandas as  pd 

from .TradeState import TradeState
from .Order import Order, Side, BacktestOrderExecutor
from .Market import MarketLabel 
from .AccountState import AccountState 

class Ticker[T, R](ABC):
    @abstractmethod
    def on_tick(self, v: T) -> R: ... 

def close_prices(v: TradeState) -> dict[str, Decimal]:
    close = v.ohlcv.xs(MarketLabel.CLOSE, level=1).dropna()
    return {cast(str, symbol): Decimal(float(price)) for symbol, price in close.items()}

class PositionDecisionTicker(Ticker[TradeState, dict[str, Decimal]]):
    """Decides how many shares to trade. position_signal is the fraction of equity
    to hold in each ticker (negative = short)."""
    POSITION_INERTIA = Decimal("0.10")  # trade only if off target by more than 10% of the target

    def __init__(self, account_state: AccountState):
        super().__init__()
        self._account = account_state

    def on_tick(self, v: TradeState) -> dict[str, Decimal]:
        prices = close_prices(v)
        equity = self._account.equity
        trades = {}
        for symbol, weight in v.position_signal.dropna().items():
            symbol = cast(str, symbol)
            if symbol not in prices: continue
            target = Decimal(float(weight)) * equity / prices[symbol]
            trade = target - self._account.shares[symbol]  # positive = buy, negative = sell
            if abs(trade) > self.POSITION_INERTIA * abs(target):
                trades[symbol] = trade
        return trades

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
        
class OrderTicker(Ticker[TradeState, list[Order]]):
    """Turns each decided trade into an Order."""
    def __init__(self, account_state: AccountState):
        super().__init__()
        self._position_decision = PositionDecisionTicker(account_state)

    def on_tick(self, v: TradeState) -> list[Order]:
        return [
            Order(symbol, abs(trade), Side.BUY if trade > 0 else Side.SELL, ts=v.ts)
            for symbol, trade in self._position_decision.on_tick(v).items()
        ]

class OrderExecutionTicker(Ticker[TradeState, list[Order]]):
    """Sends the orders and returns the ones that were filled."""
    def __init__(self, account_state: AccountState):
        super().__init__()
        self._order_ticker = OrderTicker(account_state)
        self._executor = BacktestOrderExecutor()

    def on_tick(self, v: TradeState) -> list[Order]:
        orders = self._order_ticker.on_tick(v)
        for order in orders:
            self._executor.execute(order)  # the backtest fills every order
        return orders

class PortfolioUpdateTicker(Ticker[TradeState, AccountState]):
    """Revalues the holdings, then books the filled orders."""
    def __init__(self, account_state: AccountState):
        super().__init__()
        self._cur = account_state
        self._order_execution_ticker = OrderExecutionTicker(account_state)

    def on_tick(self, v: TradeState) -> AccountState:
        account = self._cur
        prices = close_prices(v)

        # revalue first, so today's orders are sized from today's equity
        for symbol, shares in account.shares.items():
            if symbol in prices:
                account.nominal_value[symbol] = shares * prices[symbol]

        for order in self._order_execution_ticker.on_tick(v):
            qty = order.qty if order.side is Side.BUY else -order.qty
            price = prices[order.symbol]
            account.cash -= qty * price
            account.shares[order.symbol] += qty
            account.nominal_value[order.symbol] = account.shares[order.symbol] * price

        return account