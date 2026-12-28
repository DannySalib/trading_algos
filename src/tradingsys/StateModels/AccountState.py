from __future__ import annotations  

from dataclasses import dataclass, field 
from collections import defaultdict 
from decimal import  Decimal 
import operator

ZERO = Decimal(0)

def _combine(a, b, op):
    return defaultdict(Decimal, {k: op(a.get(k, ZERO), b.get(k, ZERO)) for k in a.keys() | b.keys()})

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

    def __sub__(self, other: AccountState):
        return AccountState(
            cash=self.cash - other.cash,
            shares=_combine(self.shares, other.shares, operator.sub),
            nominal_value=_combine(self.nominal_value, other.nominal_value, operator.sub),
        )

    def __add__(self, other: AccountState):
        return AccountState(
            cash=self.cash + other.cash,
            shares=_combine(self.shares, other.shares, operator.add),
            nominal_value=_combine(self.nominal_value, other.nominal_value, operator.add),
        )

    def copy(self):
        return AccountState(
            cash=self.cash,
            shares=defaultdict(Decimal, self.shares),
            nominal_value=defaultdict(Decimal, self.nominal_value),
        )