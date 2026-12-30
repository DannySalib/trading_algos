from typing import Tuple 
from decimal import Decimal

from .OrderTicker import OrderTicker
from .Ticker import Ticker
from ..StateModels import TradeState, AccountState
from ..OrderFlowModels import BacktestOrderExecutor, Order
from ..SlippageModels import BaseSlippageModel

class BacktestOrderExecutionTicker(Ticker[[TradeState], Tuple[Tuple[Order, Decimal], ...]]):
    """Sends the orders and returns the ones that were filled."""
    def __init__(self, account_state: AccountState, slippage_model: BaseSlippageModel | None = None):
        super().__init__()
        self._order_ticker = OrderTicker(account_state)
        self._backtest_order_executor = BacktestOrderExecutor(slippage_model)

    def on_tick(self, t: TradeState) -> Tuple[Tuple[Order, Decimal], ...]:
        orders = self._order_ticker.on_tick(t)
        execution_prices = [self._backtest_order_executor.execute(o, t)
                           for o in orders]
        return tuple(zip(orders, execution_prices))