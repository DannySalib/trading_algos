
from typing import Any 
from abc import ABC, abstractmethod
from decimal import Decimal

from .Order import Order, Side
from ..SlippageModels import BaseSlippageModel, AbdiRanaldoModel
from ..MarketStructure.MarketLabel import MarketLabel
from ..StateModels import TradeState

class OrderExecutor(ABC):
    def __init__(self):
        super().__init__()

    @abstractmethod
    def execute(self, o: Order, *args, **kwargs) -> Any: ...

class BacktestOrderExecutor(OrderExecutor):
    def __init__(self, slippage_model: BaseSlippageModel | None = None):
        super().__init__()
        self._slippage_model = slippage_model or AbdiRanaldoModel()

    def execute(self, o: Order, open_price: float, t: TradeState) -> Decimal:
        """Fills at open_price. t is the state when the order was created, so
        spread, volume and volatility use nothing from the fill day."""
        # assume we always have flawless execution for now 
        bid_ask_spread = None
        if isinstance(self._slippage_model, (AbdiRanaldoModel)):
            bid_ask_spread = self._slippage_model.estimate_market_spread(
                highs=t.get_symbol_highs(o.symbol),
                lows=t.get_symbol_lows(o.symbol),
                closes=t.get_symbol_closes(o.symbol),
            )

        execution_price = self._slippage_model.estimate_trade_price(
            current_price=open_price,
            order_size=float(o.qty),
            avg_daily_volume=t.get_symbol_daily_volume(o.symbol),
            is_buy=o.side is Side.BUY,
            volatility=t.get_cur_symbol_daily_volatility(o.symbol),
            bid_ask_spread=bid_ask_spread
        )
        return Decimal(str(execution_price))