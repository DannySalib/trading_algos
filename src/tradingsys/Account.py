from abc import ABC
from .AccountState import AccountState, BacktestAccountState

class Account(ABC):
    def __init__(self, account_state: AccountState | None = None):
        self._account_state  = account_state or AccountState()

class BacktestAccount(Account):
    def __init__(self, account_state: BacktestAccountState | None = None):
        super().__init__(account_state or BacktestAccountState())
