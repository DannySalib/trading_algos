from __future__ import annotations 

from .Ticker import Ticker 
from ..Order import Order, Side 
from ..FeeModels import Fee, SECFee, TAFFee

from decimal import Decimal


class TransactionTicker(Ticker[tuple[Order, Decimal], Decimal]):
    def __init__(self, fees: list[Fee] | None = None):
        super().__init__()
        self._fees = fees or [SECFee(), TAFFee()]

    def on_tick(self, v: tuple[Order, Decimal]) -> Decimal:
        order, price = v
        if order.side is not Side.SELL: return Decimal(0)
        return sum((f.apply(order.qty * price) for f in self._fees), start=Decimal("0"))