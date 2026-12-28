from tradingsys.FeeModels.Fee import Fee
from .. import TradingSystemEnvironmentConstants


from dataclasses import dataclass
from decimal import Decimal


@dataclass(slots=True)
class TAFFee(Fee):
    NAME = "TAF"
    value: Decimal = TradingSystemEnvironmentConstants.FEE_TAF_RATE
    FEE_TAF_CAP: Decimal = TradingSystemEnvironmentConstants.FEE_TAF_CAP

    def apply(self, v):
        return max(min(super().apply(v), self.FEE_TAF_CAP), Decimal("0.01"))