from dataclasses import dataclass
from decimal import Decimal
from  typing import Self 

@dataclass(frozen=True, slots=True)
class AccountState:
    ...
    
    @classmethod
    def from_config(cls, config: dict, *, validate: bool = True) -> 'Self':
        if validate: raise NotImplementedError(...)
        return cls(**config)
            
@dataclass(frozen=True, slots=True)
class BacktestAccountState(AccountState):
    # Core balances
    cash: Decimal = Decimal("0")
    equity: Decimal = Decimal("0")
    portfolio_value: Decimal = Decimal("0")
    buying_power: Decimal = Decimal("0")
    non_marginable_buying_power: Decimal = Decimal("0")

    # Margin
    initial_margin: Decimal = Decimal("0")
    maintenance_margin: Decimal = Decimal("0")
    multiplier: Decimal = Decimal("1")

    # Trading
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
