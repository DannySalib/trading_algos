from typing import cast 
from abc import ABC, abstractmethod
from decimal import Decimal

from ..StateModels.TradeState import TradeState

from ..MarketStructure.Market import MarketLabel 

class Ticker[**T, R](ABC):
    @abstractmethod
    def on_tick(self, *args: T.args, **kwargs: T.kwargs) -> R: ... 


def close_prices(v: TradeState) -> dict[str, Decimal]:
    close = v.cur_ohlcv.xs(MarketLabel.CLOSE, level=1).dropna()
    return {cast(str, symbol): Decimal(float(price)) for symbol, price in close.items()}

