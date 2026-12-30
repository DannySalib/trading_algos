from __future__ import annotations 

from ..OrderFlowModels.Side import Side
from .Ticker import Ticker 
from ..OrderFlowModels.Order import Order 
from ..FeeModels import Fee, SECFee, TAFFee


from decimal import Decimal

class BacktestTransactionTicker(Ticker[[Order, Decimal], Decimal]):
    DEFAULT_FEES = [
        SECFee(),
        TAFFee()
    ]

    def __init__(self, fees: list[Fee] | None = None):
        super().__init__()
        self._fees = fees or self.DEFAULT_FEES

    def on_tick(self, o: Order, price: Decimal) -> Decimal:
        if o.side is not Side.SELL: return Decimal(0)
        return sum((f.apply(o.qty * price) for f in self._fees), start=Decimal("0"))