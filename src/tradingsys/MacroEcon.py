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
  