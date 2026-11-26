"""
Resources:

Linear Data Transformations Used in Economics
https://www.federalreserve.gov/pubs/feds/2001/200159/200159pap.pdf

Federal Reserve Bank of St. Louis (FRED API)
https://fred.stlouisfed.org/
"""
from __future__ import annotations

from typing import Callable
from dataclasses import dataclass
from functools import cached_property
import pandas as pd 

@dataclass
class  MacroEcon:
  data_getter: Callable[[], pd.DataFrame]

  @cached_property
  def data(self) -> pd.DataFrame:
    return self.data_getter()

  @property
  def level(self):
    return self.data.xs("level", level=1, axis=1)

  @property
  def MoM(self):
    return self.data.xs("mom", level=1, axis=1)

  @property
  def YoY(self):
    return self.data.xs("yoy", level=1, axis=1)
  
  @property
  def acceleration(self):
    return self.data.xs("acceleration", level=1, axis=1)

  @property
  def diff(self):
    return self.data.xs("diff", level=1, axis=1)

  @property
  def YoY_diff(self):
    return self.data.xs("yoy_diff", level=1, axis=1)

  @property
  def QoQ(self):
    return self.data.xs("qoq", level=1, axis=1)

  @property
  def WoW(self):
    return self.data.xs("wow", level=1, axis=1)
