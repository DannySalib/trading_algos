from __future__ import annotations

from .Universe import Universe
from .DataAcquisitionPlatform import DataAcquisitionPlatform
from .Period import Period

from dataclasses import dataclass
from functools import cached_property

import numpy as np
import pandas as pd 

@dataclass
class OHLCV:
  data: pd.Dataframe 
  
  @cached_property
  def open(self):
    return self.data.xs('Open', level=1, axis=1)

  @cached_property
  def close(self):
    return self.data.xs('Close', level=1, axis=1)

  @cached_property
  def high(self):
    return self.data.xs('High', level=1, axis=1)

  @cached_property
  def low(self): 
    return self.data.xs('Low', level=1, axis=1)

  @cached_property
  def volume(self):
    return self.data.xs('Volume', level=1, axis=1)

  @cached_property
  def log_return(self):
    return np.log(self.close).diff()

