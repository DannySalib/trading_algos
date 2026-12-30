from tradingsys.TickerModels.Ticker import Ticker
from tradingsys.StateModels.TradeState import TradeState


from datetime import date
from typing import Callable


class TradeStateTicker(Ticker[[date], TradeState | None]):
    def __init__(self, get_trade_state: Callable[[date], TradeState]):
        super().__init__()
        self._get_trade_state = get_trade_state

    def on_tick(self, v: date) -> TradeState | None:
        try: return self._get_trade_state(v)
        except KeyError: return None