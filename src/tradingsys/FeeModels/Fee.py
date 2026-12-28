from __future__ import annotations 
from dataclasses import dataclass
from typing import ClassVar

from decimal import Decimal 

FEE_MAP: dict[str, type[Fee]] = {}

@dataclass(slots=True)
class Fee:
    NAME: ClassVar[str]          
    value: Decimal
    desc: str = ""
    
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        FEE_MAP[cls.NAME] = cls

    def __post_init__(self):
        self.value = Decimal(str(self.value))

    def apply(self, v: Decimal) -> Decimal:
        return v * self.value

    @classmethod
    def from_config(cls, f, validate): ... 


