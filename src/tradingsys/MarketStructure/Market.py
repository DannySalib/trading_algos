from __future__ import annotations

from functools import cached_property
import asyncio 
import logging
from dataclasses import dataclass
from datetime import date   
from typing import cast 

import numpy as np
import pandas as pd

from .MarketDataAcquisitionClient import MarketDataAcquisitionClient, get_market_data_getter
from .MarketLabel import MarketLabel 

from .. import util
from ..Period import Period 
from ..Universe import Universe
from ..Benchmark import Benchmark, BenchmarkTicker
from . import market_util 

from ..TradingSystemEnvironmentConstants import (
   BDAYS_IN_YEAR,
)

log = logging.getLogger(__name__)

@dataclass(frozen=True, eq=False)
class Market:
  market_daq_client: MarketDataAcquisitionClient
  universe: Universe
  period: Period
  benchmark_ticker: BenchmarkTicker

  @cached_property
  def ohlcv_data(self):
      data_getter = get_market_data_getter(self.market_daq_client)
      # Use memory for quick data access during development & testing
      @util.memory.cache
      def get_data(tickers: list[str], t0: date, tf: date):
          return asyncio.run(data_getter(tickers, t0, tf))

      tickers = self.universe.tickers
      benchmark = self.benchmark_ticker.name

      tickers = tuple(tickers) if benchmark in tickers else (*tickers, benchmark)

      with util.stage(log, f"Market data for {len(tickers)} tickers (no fetch lines = cached)"):
          data = get_data(
              tickers,
              self.period.t0,
              self.period.tf,
          )

      close = market_util.close(data)
      log.info("Market data: %d days x %d tickers", *close.shape)
      missing = close.columns[close.isna().all()].tolist()
      if missing:
          log.warning("No prices for %d tickers: %s", len(missing), ", ".join(missing[:10]))
      return data

  @cached_property
  def benchmark(self) -> Benchmark:
    return Benchmark(self.ohlcv_data[self.benchmark_ticker.name])
  
  @cached_property
  def open(self) -> pd.DataFrame:
    return market_util.open(self.ohlcv_data)

  @cached_property
  def close(self) -> pd.DataFrame:
    return market_util.close(self.ohlcv_data)

  @cached_property
  def high(self) -> pd.DataFrame:
    return market_util.high(self.ohlcv_data)

  @cached_property
  def low(self)  -> pd.DataFrame: 
    return market_util.low(self.ohlcv_data)

  @cached_property
  def volume(self) -> pd.DataFrame:
    return market_util.volume(self.ohlcv_data)

  @cached_property
  def log_return(self) -> pd.DataFrame:
    return cast(pd.DataFrame, market_util.log_return(self.close))

  @cached_property
  def simple_return(self) -> pd.DataFrame:
    return cast(pd.DataFrame, market_util.simple_return(self.close))

  @cached_property
  def volatility(self) -> pd.DataFrame:
    return cast(pd.DataFrame, market_util.volatility(self.simple_return))

  @property
  def lookback(self):
    return BDAYS_IN_YEAR

  

