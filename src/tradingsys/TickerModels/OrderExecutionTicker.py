from ..StateModels.AccountState import AccountState
from .OrderTicker import OrderTicker
from .Ticker import Ticker
from ..StateModels.TradeState import TradeState
from ..Order import BacktestOrderExecutor, Order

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