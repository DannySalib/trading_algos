from __future__ import annotations 
from dataclasses import dataclass
from typing import ClassVar

from decimal import Decimal 

from ..OrderFlowModels.Side import Side

FEE_MAP: dict[str, type[Fee]] = {}

@dataclass(slots=True)
class Fee:
    NAME: ClassVar[str]          
    SIDES: ClassVar[tuple[Side, ...]] = (Side.SELL,)
    value: Decimal
    desc: str = ""
    
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        FEE_MAP[cls.NAME] = cls

    def __post_init__(self):
        self.value = Decimal(str(self.value))

    def apply(self, qty: Decimal, price: Decimal) -> Decimal:
        """Unrounded fee of one trade. By default charged on the dollar value."""
        return qty * price * self.value
