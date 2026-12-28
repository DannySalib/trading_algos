from .Ticker import Ticker, close_prices
from .OrderExecutionTicker import OrderExecutionTicker
from .TransactionTicker import TransactionTicker
from ..StateModels import AccountState, TradeState
from ..Order import Side

from decimal import Decimal

class PortfolioUpdateTicker(Ticker[TradeState, AccountState]):
    """Revalues the holdings, then books the filled orders."""
    def __init__(self, account_state: AccountState):
        super().__init__()
        self._cur = account_state
        self._order_execution_ticker = OrderExecutionTicker(account_state)
        self._transaction_ticker = TransactionTicker()

    def on_tick(self, v: TradeState) -> AccountState:
        account = self._cur
        prices = close_prices(v)

        # revalue first, so today's orders are sized from today's equity
        for symbol, shares in account.shares.items():
            if symbol not in prices: continue 
            account.nominal_value[symbol] = shares * prices[symbol]

        for order in self._order_execution_ticker.on_tick(v):
            qty = order.qty if order.side is Side.BUY else -order.qty
            price = prices[order.symbol]
            fees = self._transaction_ticker.on_tick((order, price))
            account.cash -= ((qty * price) + fees)
            account.shares[order.symbol] += qty
            account.nominal_value[order.symbol] = account.shares[order.symbol] * price

        return account