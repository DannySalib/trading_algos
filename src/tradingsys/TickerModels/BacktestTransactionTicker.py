from __future__ import annotations 

from .Ticker import Ticker 
from ..OrderFlowModels.Order import Order 
from ..FeeModels import Fee, SECFee, TAFFee, CATFee

from decimal import Decimal, ROUND_CEILING

PENNY = Decimal("0.01")

class BacktestTransactionTicker(Ticker[[tuple[tuple[Order, Decimal], ...]], Decimal]):
    """Fees for one day of fills: each fee type is summed, then rounded up to the penny."""
    DEFAULT_FEES = (SECFee(), TAFFee(), CATFee())

    def __init__(self, fees: list[Fee] | None = None):
        super().__init__()
        self._fees = fees or self.DEFAULT_FEES

    def on_tick(self, fills: tuple[tuple[Order, Decimal], ...]) -> Decimal:
        total = Decimal("0")
        for fee in self._fees:
            daily = sum((fee.apply(o.qty, price) for o, price in fills if o.side in fee.SIDES), start=Decimal("0"))
            total += daily.quantize(PENNY, rounding=ROUND_CEILING)
        return total
