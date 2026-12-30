from tradingsys.FeeModels.Fee import Fee
from .. import TradingSystemEnvironmentConstants


from dataclasses import dataclass
from decimal import Decimal


@dataclass(slots=True)
class TAFFee(Fee):
    NAME = "TAF"
    fee_TAF_cap: Decimal = TradingSystemEnvironmentConstants.FEE_TAF_CAP
    value: Decimal = TradingSystemEnvironmentConstants.FEE_TAF_RATE

    def apply(self, qty, price):
        return min(qty * self.value, self.fee_TAF_cap)  # per share, not per dollar