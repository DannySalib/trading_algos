from __future__ import annotations
from matplotlib.pylab import iterable

from itertools import product
from dataclasses import dataclass
from typing import Callable, Iterable, cast

from .MarketStructure.Market import  Market
from . import SignalFunctions, util

import pandas as pd 

@dataclass(frozen=True)
class Signal[arg_value: int]:
    name: str
    args: dict[str, arg_value | list[arg_value]]

    @classmethod
    def from_config(cls, config: dict, *, validate: bool = True) -> Signal:
        from .ValidationModels import SignalValidator
        return util.from_config(cls, SignalValidator, config, "signal", validate)

    @property
    def data_getter(self) -> Callable[[Market], pd.DataFrame]:
        signal_function = getattr(SignalFunctions, self.name)

        arg_combinations = self.__get_combination_args(self.args)

        try:
            signal_function_combinations = [
                signal_function(**args)
                for args in arg_combinations
            ]
        except TypeError as e:
            raise TypeError(f'Unknown function args for {self.name}: {self.args}') from e

        signal_col_names = [
            self.name.upper() + "_" + "_".join(f"{k}_{v}" for k, v in args.items()).upper()
            for args in arg_combinations
        ]

        def getter(market: Market) -> pd.DataFrame:
            signal_dfs = [
                f(market) for f in signal_function_combinations
            ]
            result = pd.concat(signal_dfs, axis=1, keys=signal_col_names)
            result.columns = pd.MultiIndex.from_tuples(result.columns).swaplevel(0, 1)
            result.columns.names = ["Ticker", "Signal"]
            return result

        return getter

    @property
    def lookback(self) -> int:
        lbs = self.args.get("lookback_days", 0)
        return max(lbs, default=0) if isinstance(lbs, list) else lbs
        
    def __get_combination_args(self, args: dict[str, arg_value | list[arg_value]]) -> list[dict[str, arg_value]]:
        # if we have a list of values (ex x=[1,2,...]) get data for [signal(x=1), signal(x=2), ...]
        keys, values = zip(*args.items())
        combinations = product(*[
            v if isinstance(v, list) else [v] for v in values
        ])
        return [dict(zip(keys, combo)) for combo in combinations]

