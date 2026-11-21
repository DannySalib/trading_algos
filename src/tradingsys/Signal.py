from __future__ import annotations

from itertools import product
from dataclasses import dataclass
from typing import Any 

from .OHLCV import OHLCV
from . import SignalFunctions

import pandas as pd 

@dataclass
class Signal:
    name: str
    args: dict[str, Any | list[Any]]

    def __post_init__(self):
        if not hasattr(SignalFunctions, self.name):
            raise ValueError(f'Unknown signal name: {self.name}')

    @property
    def data_getter(self):
        signal_function = getattr(SignalFunctions, self.name)

        keys, values = zip(*self.args.items())
        combinations = product(*[
            v if isinstance(v, list) else [v] for v in values
        ])

        try:
            signal_function_combinations = [
                signal_function(**dict(zip(keys, combination)))
                for combination in combinations
            ]
        except TypeError as e:
            raise TypeError(f'Unknown function args for {self.name}: {self.args}') from e

        def getter(ohlcv: OHLCV):
            dfs = [f(ohlcv) for f in signal_function_combinations]
            return pd.concat([df for df in dfs], axis=1).rename(
                columns=lambda ticker: f"{self.name.upper()}_{ticker}"
            )

        return getter

    @property
    def lookback(self):
        return max(self.args.get("lookback_days", []), default=0)
