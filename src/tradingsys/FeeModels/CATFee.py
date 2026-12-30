from .Fee import Fee
from .. import TradingSystemEnvironmentConstants
from ..OrderFlowModels.Side import Side

from dataclasses import dataclass
from decimal import Decimal


@dataclass(slots=True)
class CATFee(Fee):
    NAME = "CAT"
    SIDES = (Side.BUY, Side.SELL)
    value: Decimal = TradingSystemEnvironmentConstants.FEE_CAT_RATE

    def apply(self, qty, price):
        return qty * self.value  # per share
