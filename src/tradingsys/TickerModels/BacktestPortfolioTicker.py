from .Ticker import Ticker, close_prices
from .BacktestOrderExecutionTicker import BacktestOrderExecutionTicker
from .BacktestTransactionTicker import BacktestTransactionTicker
from ..StateModels import AccountState, TradeState
from ..OrderFlowModels import Side
from ..SlippageModels import BaseSlippageModel
from ..FeeModels import Fee

class BacktestPortfolioTicker(Ticker[[TradeState], AccountState]):
    """Revalues the holdings, then books the filled orders."""
    def __init__(self, 
                 account_state: AccountState,
                 slippage_model: BaseSlippageModel | None = None,
                 fees: list[Fee] | None = None 
                 ):
        super().__init__()
        self._cur = account_state
        self._order_execution_ticker = BacktestOrderExecutionTicker(account_state, slippage_model)
        self._transaction_ticker = BacktestTransactionTicker(fees)

    def on_tick(self, t: TradeState) -> AccountState:
        account = self._cur
        prices = close_prices(t)

        # revalue first, so today's orders are sized from today's equity
        for symbol, shares in account.shares.items():
            if symbol not in prices: continue 
            account.nominal_value[symbol] = shares * prices[symbol]

        for order, execution_price in self._order_execution_ticker.on_tick(t):
            qty = order.qty if order.side is Side.BUY else -order.qty
            fees = self._transaction_ticker.on_tick(order, execution_price)
            account.cash -= ((qty * execution_price) + fees)
            account.shares[order.symbol] += qty
            account.nominal_value[order.symbol] = account.shares[order.symbol] * execution_price

        return account