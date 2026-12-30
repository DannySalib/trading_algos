from __future__ import annotations 

from dataclasses import dataclass
from datetime import date 
from decimal import Decimal

from .OrderType import OrderType
from .Side import Side

@dataclass(frozen=True, slots=True)
class Order:
    symbol: str
    qty: Decimal
    side: Side
    ts: date
    type: OrderType = OrderType.MARKET
    limit_price: float | None = None
