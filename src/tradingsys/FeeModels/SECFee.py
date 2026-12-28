from .Fee import Fee
from  .. import TradingSystemEnvironmentConstants 

from dataclasses import dataclass
from decimal import Decimal

@dataclass(slots=True)
class SECFee(Fee):
    NAME = "REG"
    value: Decimal = TradingSystemEnvironmentConstants.FEE_SEC_RATE