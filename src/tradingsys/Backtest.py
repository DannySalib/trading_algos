from __future__ import annotations

from dataclasses import dataclass
from typing import Self

from .Account import BacktestAccount 
from .AccountState import BacktestAccountState

@dataclass(frozen=True)
class Backtest:
    account: BacktestAccount

    @classmethod
    def from_config(cls, config: dict, *, validate: bool = True) -> 'Self':
        if validate: raise NotImplementedError(...)
        return cls(
            account=BacktestAccount.from_config(config["account"], validate=validate)
        )