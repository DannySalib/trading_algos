from __future__ import annotations

from datetime import date
from dataclasses import dataclass 
import pandas as pd 

@dataclass(frozen=True, slots=True)
class TradeState:
    ts: date
    ohlcv: pd.Series
    position_signal: pd.Series