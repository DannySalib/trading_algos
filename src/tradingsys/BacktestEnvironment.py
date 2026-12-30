from __future__ import annotations

from dataclasses import dataclass, field 
from typing import Self, Callable, cast
from decimal import Decimal
from collections import defaultdict
from datetime import date

import numpy as np 
import pandas as pd 

from .TickerModels.DateTicker import DateTicker
from .TickerModels.TradeStateTicker import TradeStateTicker
from .StateModels.TradeState import TradeState 
from .Period import Period
from .StateModels.AccountState import AccountState
from .TickerModels.BacktestPortfolioTicker import BacktestPortfolioTicker

@dataclass(slots=True)
class BacktestEnvironment:
    # Core balances
    state: AccountState  

    initial_margin: Decimal
    maintenance_margin: Decimal 

    position: dict[str, Decimal] = field(default_factory=lambda: defaultdict(Decimal))
    
    beginning_cash: Decimal = Decimal("0") 
    
    # ===== Other considerations but prob unhelpful =====  
    # non_marginable_buying_power: Decimal = Decimal("0")
    
    multiplier: Decimal = Decimal("1")

    daytrade_count: int = 0
    # daytrading_buying_power = 4 * (last_equity - last_maintenance_margin)
    # https://forum.alpaca.markets/t/daytrading-buying-power-how-to-calculate-it/1700/2
    daytrading_buying_power: Decimal = Decimal("0")
    pattern_day_trader: bool = False
    trading_blocked: bool = False
    account_blocked: bool = False
    shorting_enabled: bool = False

    # Positions
    long_market_value: Decimal = Decimal("0")
    short_market_value: Decimal = Decimal("0")
    position_market_value: Decimal = Decimal("0")

    # Fees
    accrued_fees: Decimal = Decimal("0")
    pending_reg_taf_fees: Decimal = Decimal("0")

    # Metadata
    id: str | None = None
    account_number: str | None = None
    currency: str = "USD"
    status: str = "ACTIVE"

    @property
    def portfolio_value(self) -> Decimal:
        return self.equity

    @property
    def equity(self):
        # TODO should we look at yesterdays close instead?
        return self.state.cash + sum(self.state.nominal_value.values(), start=0)

    def simulate_equity(
            self,
            period: Period,
            get_trade_state: Callable[[date], TradeState],
        ) -> pd.Series:

        date_ticker = DateTicker(period.t0, period.tf)
        trade_state_ticker = TradeStateTicker(get_trade_state)
        updater = BacktestPortfolioTicker(self.state)

        equity = {}
        while (ts := date_ticker.on_tick()) is not None:
            trade_state = trade_state_ticker.on_tick(ts)
            if trade_state is not None:
                self.state = updater.on_tick(trade_state)
            equity[ts] = float(self.state.equity)
        return pd.Series(equity, dtype=float)  
    
    @classmethod
    def from_config(cls, config: dict, *, validate: bool = True) -> 'Self':
        if validate: raise NotImplementedError(...)
        return cls(
            state=AccountState(**config.pop("state")),
            **config
        )

def D(value) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))

