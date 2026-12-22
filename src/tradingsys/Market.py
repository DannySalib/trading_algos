from __future__ import annotations

from functools import cached_property
import asyncio 
from enum import StrEnum
from dataclasses import dataclass
from datetime import date   
from typing import cast 

import numpy as np
import pandas as pd 

from . import util
from .Period import Period 
from .Universe import Universe
from .Benchmark import Benchmark, BenchmarkTicker

from .TradingSystemEnvironmentConstants import (
   BDAYS_IN_MONTH,
   BDAYS_IN_YEAR,
)

class MarketDataAcquisitionClient(StrEnum):
  YFINANCE = "yfinance"

  @classmethod
  def from_config(cls, config: str, *, validate: bool = True) -> MarketDataAcquisitionClient:
      from .ValidationModels import MarketDataAcquisitionClientValidator
      return util.from_config(cls, MarketDataAcquisitionClientValidator, config, "market_daq_client", validate)

class MarketLabel:
  OPEN = "Open"
  HIGH = "High"
  LOW = "Low"
  CLOSE = "Close"
  VOLUME = "Volume"

@dataclass(frozen=True, eq=False)
class Market:
  market_daq_client: MarketDataAcquisitionClient
  universe: Universe
  period: Period
  benchmark_ticker: BenchmarkTicker

  @cached_property
  def ohlcv_data(self):
      try:
          data_getter = _GETTERS[self.market_daq_client]
      except KeyError as e:
          raise KeyError(
              f"Can't find data getter for client: {self.market_daq_client.name}"
          ) from e

      # Use memory for quick data access during development & testing
      @util.memory.cache
      def get_data(tickers: list[str], t0: date, tf: date):
          return asyncio.run(data_getter(tickers, t0, tf))

      tickers = self.universe.tickers
      benchmark = self.benchmark_ticker.name

      tickers = tuple(tickers) if benchmark in tickers else (*tickers, benchmark)

      return get_data(
          tickers,
          self.period.t0,
          self.period.tf,
      )

  @cached_property
  def benchmark(self) -> Benchmark:
    return Benchmark(self.ohlcv_data[self.benchmark_ticker.name])
  
  @cached_property
  def open(self) -> pd.DataFrame:
    return self.ohlcv_data.xs(MarketLabel.OPEN, level=1, axis=1)

  @cached_property
  def close(self) -> pd.DataFrame:
    return self.ohlcv_data.xs(MarketLabel.CLOSE, level=1, axis=1)

  @cached_property
  def high(self) -> pd.DataFrame:
    return self.ohlcv_data.xs(MarketLabel.HIGH, level=1, axis=1)

  @cached_property
  def low(self)  -> pd.DataFrame: 
    return self.ohlcv_data.xs(MarketLabel.LOW, level=1, axis=1)

  @cached_property
  def volume(self) -> pd.DataFrame:
    return self.ohlcv_data.xs(MarketLabel.VOLUME, level=1, axis=1)

  @cached_property
  def log_return(self) -> pd.DataFrame:
    return cast(pd.DataFrame, util.log_return(self.close))

  @cached_property
  def simple_return(self) -> pd.DataFrame:
    return cast(pd.DataFrame, util.simple_return(self.close))

  @cached_property
  def volatility(self) -> pd.DataFrame:
    return self.simple_return.rolling(3*BDAYS_IN_MONTH).std() * np.sqrt(BDAYS_IN_YEAR)

  @property
  def lookback(self):
    return BDAYS_IN_YEAR

def _get_yfinance_market_data(*args, **kwargs):
    from .yahoo_finance import get_yfinance_market_data
    return get_yfinance_market_data(*args, **kwargs)

_GETTERS = {
    MarketDataAcquisitionClient.YFINANCE: _get_yfinance_market_data,
}