from __future__ import annotations

from typing import cast
from functools import cached_property
from enum import StrEnum
from dataclasses import dataclass

import pandas as pd 

from .MarketStructure import market_util
from . import util 

class BenchmarkTicker(StrEnum):
    SPY = "SPY"
  
    @classmethod
    def from_config(cls, config: str, *, validate: bool = True) -> BenchmarkTicker:
        from .ValidationModels import BenchmarkTickerValidator
        return util.from_config(cls, BenchmarkTickerValidator, config, "benchmark_ticker", validate)

@dataclass(frozen=True, eq=False)
class Benchmark:
    ohlcv_data: pd.DataFrame

    @cached_property
    def open(self) -> pd.Series:
        return self.ohlcv_data.Open

    @cached_property
    def close(self) -> pd.Series:
        return self.ohlcv_data.Close

    @cached_property
    def high(self) -> pd.Series:
        return self.ohlcv_data.High

    @cached_property
    def low(self)  -> pd.Series: 
        return self.ohlcv_data.Low

    @cached_property
    def equity(self) -> pd.Series:
        return cast(pd.Series, market_util.equity(self.simple_return))

    @cached_property
    def simple_return(self) -> pd.Series:
        return cast(pd.Series, market_util.simple_return(self.close))

    @cached_property
    def log_return(self) -> pd.Series:
        return cast(pd.Series, market_util.log_return(self.close))

    def during(self, s: pd.Series) -> pd.Series:
        return s