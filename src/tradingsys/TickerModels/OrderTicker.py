from .PositionDecisionTicker import PositionDecisionTicker
from .Ticker import Ticker
from ..StateModels import TradeState, AccountState
from ..OrderFlowModels import Order, Side

class OrderTicker(Ticker[[TradeState], list[Order]]):
    """Turns each decided trade into an Order."""
    def __init__(self, account_state: AccountState):
        super().__init__()
        self._position_decision = PositionDecisionTicker(account_state)

    def on_tick(self, t: TradeState) -> list[Order]:
        return [
            Order(symbol, abs(trade), Side.BUY if trade > 0 else Side.SELL, ts=t.ts)
            for symbol, trade in self._position_decision.on_tick(t).items()
        ]