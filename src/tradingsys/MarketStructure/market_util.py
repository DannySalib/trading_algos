
from typing import cast 
import pandas as pd 
import numpy as np 

from .MarketLabel import MarketLabel
from ..TradingSystemEnvironmentConstants import BDAYS_IN_MONTH, BDAYS_IN_YEAR

def open(ohlcv_data: pd.DataFrame) -> pd.DataFrame:
  return cast(pd.DataFrame, ohlcv_data.xs(MarketLabel.OPEN, level=1, axis=1))

def close(ohlcv_data: pd.DataFrame) -> pd.DataFrame:
  return cast(pd.DataFrame, ohlcv_data.xs(MarketLabel.CLOSE, level=1, axis=1))

def high(ohlcv_data: pd.DataFrame) -> pd.DataFrame:
  return cast(pd.DataFrame, ohlcv_data.xs(MarketLabel.HIGH, level=1, axis=1))

def low(ohlcv_data: pd.DataFrame)  -> pd.DataFrame: 
  return cast(pd.DataFrame, ohlcv_data.xs(MarketLabel.LOW, level=1, axis=1))

def volume(ohlcv_data: pd.DataFrame) -> pd.DataFrame:
  return cast(pd.DataFrame, ohlcv_data.xs(MarketLabel.VOLUME, level=1, axis=1))

def log_return(close: pd.Series | pd.DataFrame) -> pd.Series | pd.DataFrame:
    return close.apply(np.log).diff()

def simple_return(close: pd.Series | pd.DataFrame) -> pd.Series | pd.DataFrame:
    return close.pct_change()

def equity(simple_returns: pd.Series | pd.DataFrame) -> pd.Series | pd.DataFrame:
    return (1 + simple_returns).cumprod()

def volatility(simple_returns: pd.Series | pd.DataFrame) -> pd.Series | pd.DataFrame:
    return simple_returns.rolling(3*BDAYS_IN_MONTH).std() * np.sqrt(BDAYS_IN_YEAR)