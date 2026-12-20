from __future__ import annotations 
from dataclasses import dataclass
from typing import ClassVar

FEE_MAP: dict[str, type[Fee]] = {}

@dataclass(frozen=True)
class Fee:
    NAME: ClassVar[str]          
    value: float
    desc: str
    
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        FEE_MAP[cls.NAME] = cls

    def apply(self): raise NotImplementedError()

    @classmethod
    def from_config(cls, f, validate): ... 

class RegFee(Fee):
    NAME = "REG"
    

class TAFFee(Fee):
    NAME = "TAF"

