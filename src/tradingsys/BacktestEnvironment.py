from __future__ import annotations

from dataclasses import dataclass, field 
from typing import Self, Callable, cast
from decimal import Decimal
from collections import defaultdict
from datetime import date
import logging
from time import perf_counter
import numpy as np 
import pandas as pd 

from .TickerModels.DateTicker import DateTicker
from .TickerModels.TradeStateTicker import TradeStateTicker
from .StateModels.TradeState import TradeState 
from .Period import Period
from .StateModels.AccountState import AccountState
from .TickerModels.BacktestPortfolioTicker import BacktestPortfolioTicker

log = logging.getLogger(__name__)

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

        log.debug("Initializing tickers for backtest")
        date_ticker = DateTicker(period.t0, period.tf)
        trade_state_ticker = TradeStateTicker(get_trade_state)
        updater = BacktestPortfolioTicker(self.state)

        start_equity = float(self.state.equity)
        log.info("Backtesting %s from $%s", period, f"{start_equity:,.2f}")
        equity = {}
        days = 0
        start = perf_counter()
        while (ts := date_ticker.on_tick()) is not None:
            trade_state = trade_state_ticker.on_tick(ts)
            if trade_state is not None:
                self.state = updater.on_tick(trade_state)
                days += 1
            equity[ts] = float(self.state.equity)
        end_equity = float(self.state.equity)
        log.info("Backtest done in %.1fs: %d trading days, %d fills, fees $%s, "
                 "equity $%s -> $%s (%+.2f%%)",
                 perf_counter() - start, days, updater.total_fills,
                 f"{updater.total_fees:,.2f}", f"{start_equity:,.2f}", f"{end_equity:,.2f}",
                 (end_equity / start_equity - 1) * 100 if start_equity else 0)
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

