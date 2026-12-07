from __future__ import annotations

from functools import cached_property
import asyncio 
from enum import StrEnum
from datetime import date   

import numpy as np
import pandas as pd 

from .Memory import Memory
from .Period import Period 
from .Universe import Universe
from .BusinessConstants import BDAYS_IN_MONTH, BDAYS_IN_YEAR
from .BenchmarkTicker import BenchmarkTicker

BATCH_SIZE = 100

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

  @cached_property
  def data(self) -> pd.DataFrame:
      try:
          data_getter = _GETTERS[self._client]
      except KeyError as e:
          raise KeyError(
              f"Can't find data getter for client: {self._client.name}"
          ) from e

      # Use memory for quick data access during development & testing
      @Memory.cache
      def get_data(tickers: list[str], t0: date, tf: date):
          return asyncio.run(data_getter(tickers, t0, tf))

      tickers = self._universe.tickers
      benchmark = self._benchmark_ticker.name
      tickers = tuple(tickers) if benchmark in tickers else (*tickers, benchmark)

      return get_data(
          tickers,
          self._period.t0,
          self._period.tf,
      )
  
  @cached_property
  def open(self) -> pd.DataFrame:
    return self.data.xs('Open', level=1, axis=1)

  @cached_property
  def close(self) -> pd.DataFrame:
    return self.data.xs('Close', level=1, axis=1)

  @cached_property
  def high(self) -> pd.DataFrame:
    return self.data.xs('High', level=1, axis=1)

  @cached_property
  def low(self)  -> pd.DataFrame: 
    return self.data.xs('Low', level=1, axis=1)

  @cached_property
  def volume(self) -> pd.DataFrame:
    return self.data.xs('Volume', level=1, axis=1)

  @cached_property
  def log_return(self) -> pd.DataFrame:
    return np.log(self.close).diff()

  @cached_property
  def simple_return(self) -> pd.DataFrame:
    return self.close.pct_change()

  @cached_property
  def volatility(self) -> pd.DataFrame:
    return self.simple_return.rolling(3*BDAYS_IN_MONTH).std() * np.sqrt(BDAYS_IN_YEAR)

  @property
  def lookback(self):
    return BDAYS_IN_YEAR

  def during_period(self, df: pd.DataFrame):
     return self._period.during(df)
     
def _get_yfinance_market_data(*args, **kwargs):
    from .yahoo_finance import get_yfinance_market_data
    return get_yfinance_market_data(*args, **kwargs)

_GETTERS = {
    MarketDataAcquisitionClient.YFINANCE: _get_yfinance_market_data,
}