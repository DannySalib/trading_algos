from abc import ABC
from dataclasses import dataclass
from typing import ClassVar

from .AccountState import AccountState, BacktestAccountState

@dataclass(frozen=True)
class Account(ABC):
    STATE_CLS: ClassVar[type[AccountState]] = AccountState

    state: AccountState

    @classmethod
    def from_config(cls, config: dict, *, validate: bool = True):
        if validate: raise NotImplementedError(...)

        return cls(
            state=cls.STATE_CLS.from_config(config, validate=validate)
        )


class BacktestAccount(Account):
    STATE_CLS = BacktestAccountState
