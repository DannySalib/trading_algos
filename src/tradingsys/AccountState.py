from __future__ import annotations  

from dataclasses import dataclass, field 
from collections import defaultdict 
from decimal import  Decimal 

@dataclass
class AccountState:
    cash: Decimal
    shares: dict[str, Decimal] = field(default_factory=lambda: defaultdict(Decimal))
    nominal_value: dict[str, Decimal] = field(default_factory=lambda: defaultdict(Decimal))

    def reset_data(self):
        self.shares.clear()
        self.nominal_value.clear()
    
    @property
    def equity(self):
        # TODO should we look at yesterdays close instead?
        return self.cash + sum(self.nominal_value.values(), start=0)