from typing import Tuple 
from decimal import Decimal

from .Ticker import Ticker
from ..StateModels import TradeState
from ..OrderFlowModels import BacktestOrderExecutor, Order
from ..SlippageModels import BaseSlippageModel

class BacktestOrderExecutionTicker(Ticker[[list[Order], TradeState, TradeState], Tuple[Tuple[Order, Decimal], ...]]):
    """Fills yesterday's orders at today's open and returns the ones that were filled."""
    def __init__(self, slippage_model: BaseSlippageModel | None = None):
        super().__init__()
        self._backtest_order_executor = BacktestOrderExecutor(slippage_model)

    def on_tick(self, orders: list[Order], decided: TradeState, t: TradeState) -> Tuple[Tuple[Order, Decimal], ...]:
        opens = t.get_open_prices()
        return tuple(
            (o, self._backtest_order_executor.execute(o, float(opens[o.symbol]), decided))
            for o in orders if o.symbol in opens  # no open today => not filled
        )
