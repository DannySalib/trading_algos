from __future__ import annotations

from typing import Any

from itertools import product

from pydantic import field_validator

from .BaseValidator import BaseValidator
from .BenchmarkTickerValidator import BenchmarkTickerValidator
# from ._MacroEconDataAcquisitionClientValidator import MacroEconDataAcquisitionClientValidator
from .MarketDataAcquisitionClientValidator import MarketDataAcquisitionClientValidator
from .PeriodValidator import PeriodValidator
from .SignalValidator import SignalValidator
from .UniverseValidator import UniverseValidator

type UnimplementedValidator = Any 

class TradingSystemEnvironmentValidator(BaseValidator):
    """The whole tradingsysenv.json. Each key is checked by the validator of the same name."""
    period: PeriodValidator
    universe: UniverseValidator
    signals: list[SignalValidator]
    market_daq_client: MarketDataAcquisitionClientValidator
    # macro_econ_daq_client: MacroEconDataAcquisitionClientValidator
    benchmark_ticker: BenchmarkTickerValidator
    backtest: UnimplementedValidator
    fees: UnimplementedValidator

    @field_validator("signals")
    @classmethod
    def must_have_signals_without_repeats(cls, signals: list[SignalValidator]):
        if not signals:
            raise ValueError("is empty; list at least one signal")

        first_seen = {}  # one concrete signal, e.g. ("absolute_momentum", (("lookback_days", 64), ("skip_days", 5))) -> entry
        for i, signal in enumerate(signals):
            for concrete in concrete_signals(signal):
                if first_seen.setdefault(concrete, i) != i:
                    raise ValueError(f"entry {i} repeats entry {first_seen[concrete]}: {describe_signal(concrete)}")
        return signals


def concrete_signals(signal: SignalValidator) -> list[tuple]:
    """Lists like lookback_days=[64, 107] mean two signals; spell out every one of them."""
    keys = sorted(signal.args)
    choices = [v if isinstance(v, list) else [v] for v in (signal.args[k] for k in keys)]
    return [(signal.name, tuple(zip(keys, combo))) for combo in product(*choices)]


def describe_signal(concrete: tuple) -> str:
    name, args = concrete
    return f"{name}({', '.join(f'{k}={v}' for k, v in args)})"
