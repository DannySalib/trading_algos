import pandas as pd


from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class TradeState:
    ts: date
    ohlcv: pd.Series
    position_signal: pd.Series