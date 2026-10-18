from __future__ import annotations

from itertools import product

from ...models.signal_model import SignalModel
from .signal import Signal


def construct_signals(signals: list[SignalModel]) -> list[Signal]:
    try:
        return [Signal(s) for s in _expand(signals)]
    except (AttributeError, TypeError, ValueError) as e:
        raise RuntimeError("Failed to initialize forecasts") from e


def _expand(signals: list[SignalModel]) -> list[SignalModel]:
    return [
        s.model_copy(update={"function_args": dict(zip(s.function_args, combo))})
        for s in signals
        for combo in product(*(v if isinstance(v, list) else [v] for v in s.function_args.values()))
    ]
