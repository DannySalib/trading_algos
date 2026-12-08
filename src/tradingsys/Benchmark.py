
from functools import cached_property
from enum import StrEnum
from dataclasses import dataclass

import pandas as pd 

from . import util

class BenchmarkTicker(StrEnum):
    SPY = "SPY"

@dataclass
class Benchmark:
    ohlcv_data: pd.DataFrame

    @cached_property
    def open(self) -> pd.Series[float]:
        return self.ohlcv_data.Open

    @cached_property
    def close(self) -> pd.Series[float]:
        return self.ohlcv_data.Close

    @cached_property
    def high(self) -> pd.Series[float]:
        return self.ohlcv_data.High

    @cached_property
    def low(self)  -> pd.Series[float]: 
        return self.ohlcv_data.Low

    @cached_property
    def equity(self) -> pd.Series[float]:
        return util.equity(self.simple_return)

    @cached_property
    def simple_return(self) -> pd.Series[float]:
        return util.simple_return(self.close)

    @cached_property
    def log_return(self) -> pd.Series:
        return util.log_return(self.close)

    def during(self, s: pd.Series) -> pd.Series:
        return s