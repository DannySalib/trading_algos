from typing import cast, ClassVar

import pandas as pd
import numpy as np 

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from ..MarketStructure import MarketLabel
from ..TradingSystemEnvironmentConstants import  BDAYS_IN_MONTH, BDAYS_IN_YEAR


@dataclass(frozen=True, slots=True)
class TradeState:
    lookback: ClassVar[int] = 2*BDAYS_IN_MONTH
    
    ts: date
    pit_ohlcv: pd.DataFrame
    pit_volatility: pd.DataFrame
    position_signal: pd.Series

    @property
    def cur_ohlcv(self) -> pd.Series:
        return self.pit_ohlcv.iloc[-1]

    @classmethod
    def create_lookback(cls, df: pd.DataFrame, ts: date):
        return df.loc[:pd.Timestamp(ts)].iloc[-cls.lookback:]

    def get_open_prices(self) -> dict[str, Decimal]:
        return self._get_prices(MarketLabel.OPEN)

    def get_close_prices(self) -> dict[str, Decimal]:
        return self._get_prices(MarketLabel.CLOSE)
    
    def _get_prices(self, label: str) -> dict[str, Decimal]:
        prices = self.cur_ohlcv.xs(label, level=1).dropna()
        return {cast(str, symbol): Decimal(float(price)) for symbol, price in prices.items()}
    
    def get_cur_symbol_close(self, symbol: str) -> float:
        try:
            return self.pit_ohlcv[(symbol, MarketLabel.CLOSE)].iloc[-1]
        except KeyError as e:
            raise KeyError(f'({self.ts}) Could not get current close for symbol: {symbol}') from e
    
    def get_cur_symbol_daily_volatility(self, symbol: str) -> float:
        try:
            return self.pit_volatility[symbol].iloc[-1] / np.sqrt(BDAYS_IN_YEAR)
        except KeyError as e:
            raise KeyError(f'({self.ts}) Could not get current volatility for symbol: {symbol}') from e

    def get_symbol_daily_volume(self, symbol: str, lookback: int | None = None) -> float:
        lookback = lookback or self.lookback
        try:
            return self.pit_ohlcv.tail(lookback)[(symbol, MarketLabel.VOLUME)].mean()
        except KeyError as e:
            raise KeyError(f'({self.ts}) Could not get daily volume for symbol: {symbol}') from e

    def get_symbol_closes(self, symbol: str, lookback: int | None = None) -> pd.Series:
        lookback = lookback or self.lookback
        try:
            return self.pit_ohlcv.tail(lookback)[(symbol, MarketLabel.CLOSE)]
        except KeyError as e:
            raise KeyError(f'({self.ts}) Could not get closes for symbol: {symbol}') from e
    
    def get_symbol_highs(self, symbol: str, lookback: int | None = None) -> pd.Series:
        lookback = lookback or self.lookback
        try:
            return self.pit_ohlcv.tail(lookback)[(symbol, MarketLabel.HIGH)]
        except KeyError as e:
            raise KeyError(f'({self.ts}) Could not get highs for symbol: {symbol}') from e

    def get_symbol_lows(self, symbol: str, lookback: int | None = None) -> pd.Series:
        lookback = lookback or self.lookback
        try:
            return self.pit_ohlcv.tail(lookback)[(symbol, MarketLabel.LOW)]
        except KeyError as e:
            raise KeyError(f'({self.ts}) Could not get lows for symbol: {symbol}') from e