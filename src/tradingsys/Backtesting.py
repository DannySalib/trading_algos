
from .Portfolio import Portfolio

class BacktestPortfolio(Portfolio):
    def __init__(self, beginning_balance: float = 100_000):
        super().__init__()
        self._balance = beginning_balance 

    @property
    def balance(self):
        return self._balance