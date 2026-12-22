from __future__ import annotations 

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date 
from enum import Enum
from decimal import Decimal

class Side(Enum):
    BUY = "buy"
    SELL = "sell"

class OrderType(Enum):
    MARKET = "market"
    LIMIT = "limit"

@dataclass(frozen=True, slots=True)
class Order:
    symbol: str
    qty: Decimal
    side: Side
    ts: date
    type: OrderType = OrderType.MARKET
    limit_price: float | None = None

class OrderExecutor(ABC):
    def __init__(self):
        super().__init__()

    @abstractmethod
    def execute(self, o: Order) -> None: ... 


class BacktestOrderExecutor(OrderExecutor):
    def __init__(self):
        super().__init__()

    def execute(self, o: Order):
        # assume we always have flawless execution for now 
        return
    