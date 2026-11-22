from __future__ import annotations

from typing import Callable
from dataclasses import dataclass
from functools import cached_property

import numpy as np
import pandas as pd 

BDAYS_IN_YEAR = 252
BDAYS_IN_MONTH = 23

@dataclass
class  Market:
  data_getter: Callable[[], pd.DataFrame]

  @cached_property
  def data(self) -> pd.DataFrame:
    try:
      return self.data_getter()
    except: ... # TODO 
  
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