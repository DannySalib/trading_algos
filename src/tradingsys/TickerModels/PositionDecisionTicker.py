
from .Ticker import Ticker, close_prices
from ..StateModels import TradeState, AccountState


from decimal import Decimal
from typing import cast


class PositionDecisionTicker(Ticker[[TradeState], dict[str, Decimal]]):
    """Decides how many shares to trade. position_signal is the fraction of equity
    to hold in each ticker (negative = short)."""
    POSITION_INERTIA = Decimal("0.10")  # trade only if off target by more than 10% of the target

    def __init__(self, account_state: AccountState):
        super().__init__()
        self._account = account_state

    def on_tick(self, t: TradeState) -> dict[str, Decimal]:
        prices = close_prices(t)
        equity = self._account.equity
        trades = {}
        for symbol, weight in t.position_signal.dropna().items():
            symbol = cast(str, symbol)
            if symbol not in prices: continue
            target = Decimal(float(weight)) * equity / prices[symbol]
            trade = target - self._account.shares[symbol]  # positive = buy, negative = sell
            if abs(trade) > self.POSITION_INERTIA * abs(target):
                trades[symbol] = trade
        return trades