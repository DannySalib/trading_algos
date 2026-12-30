from .Ticker import Ticker
from .BacktestOrderExecutionTicker import BacktestOrderExecutionTicker
from .BacktestTransactionTicker import BacktestTransactionTicker
from .OrderTicker import OrderTicker
from ..StateModels import AccountState, TradeState
from ..OrderFlowModels import Order, Side
from ..SlippageModels import BaseSlippageModel
from ..FeeModels import Fee

class BacktestPortfolioTicker(Ticker[[TradeState], AccountState]):
    """One tick per trading day: fill yesterday's orders at the open, revalue,
    then create new orders after the close."""
    def __init__(self, 
                 account_state: AccountState,
                 slippage_model: BaseSlippageModel | None = None,
                 fees: list[Fee] | None = None 
                 ):
        super().__init__()
        self._cur = account_state
        self._order_ticker = OrderTicker(account_state)
        self._order_execution_ticker = BacktestOrderExecutionTicker(slippage_model)
        self._transaction_ticker = BacktestTransactionTicker(fees)
        self._orders: list[Order] = []             # waiting for the next open
        self._decided: TradeState | None = None    # state they were created from

    def on_tick(self, t: TradeState) -> AccountState:
        account = self._cur

        # 1. market open: fill the waiting orders
        fills = tuple()
        if self._decided is not None:
            fills = self._order_execution_ticker.on_tick(self._orders, self._decided, t)
        for order, execution_price in fills:
            qty = order.qty if order.side is Side.BUY else -order.qty
            account.cash -= qty * execution_price
            account.shares[order.symbol] += qty
            account.nominal_value[order.symbol] = account.shares[order.symbol] * execution_price
        account.cash -= self._transaction_ticker.on_tick(fills)

        # 2. market close: holdings traded today stay at their execution price
        prices = t.get_close_prices()
        traded = {order.symbol for order, _ in fills}
        for symbol, shares in account.shares.items():
            if symbol in traded or symbol not in prices: continue
            account.nominal_value[symbol] = shares * prices[symbol]

        # 3. after the close: orders for the next open
        self._orders = self._order_ticker.on_tick(t)
        self._decided = t
        return account
