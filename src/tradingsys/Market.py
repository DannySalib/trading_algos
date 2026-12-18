from __future__ import annotations

from functools import cached_property
import asyncio 
from enum import StrEnum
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

class  Market:
  def __init__(self,
               market_daq_client: MarketDataAcquisitionClient, 
               universe: Universe, 
               period: Period,
               benchmark_ticker: BenchmarkTicker
    ):

    self._client = market_daq_client
    self._universe = universe 
    self._period = period
    self._benchmark_ticker = benchmark_ticker
    self.__benchmark_ohlcv_data: pd.DataFrame | None = None # defined after calling self.ohlcv_data 
    
  @cached_property
  def ohlcv_data(self) -> pd.DataFrame:
      try:
          data_getter = _GETTERS[self._client]
      except KeyError as e:
          raise KeyError(
              f"Can't find data getter for client: {self._client.name}"
          ) from e

      # Use memory for quick data access during development & testing
      @util.memory.cache
      def get_data(tickers: list[str], t0: date, tf: date):
          return asyncio.run(data_getter(tickers, t0, tf))

      tickers = self._universe.tickers
      benchmark = self._benchmark_ticker.name

      assert tickers is not None 
      tickers = tuple(tickers) if benchmark in tickers else (*tickers, benchmark)

      data = get_data(
          tickers,
          self._period.t0,
          self._period.tf,
      )

      self.__benchmark_ohlcv_data = data[benchmark]
      if benchmark not in tickers: del data[benchmark]
      
      return data 

  @cached_property
  def benchmark(self) -> Benchmark:
    _ = self.ohlcv_data
    assert self.__benchmark_ohlcv_data is not None 
    return Benchmark(self.__benchmark_ohlcv_data)
  
  @cached_property
  def open(self) -> pd.DataFrame:
    return self.ohlcv_data.xs('Open', level=1, axis=1)

  @cached_property
  def close(self) -> pd.DataFrame:
    return self.ohlcv_data.xs('Close', level=1, axis=1)

  @cached_property
  def high(self) -> pd.DataFrame:
    return self.ohlcv_data.xs('High', level=1, axis=1)

  @cached_property
  def low(self)  -> pd.DataFrame: 
    return self.ohlcv_data.xs('Low', level=1, axis=1)

  @cached_property
  def volume(self) -> pd.DataFrame:
    return self.ohlcv_data.xs('Volume', level=1, axis=1)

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