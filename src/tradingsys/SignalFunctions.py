from __future__ import annotations

import pandas as pd 
import numpy as np 
from .MarketStructure.Market import  Market

# these functions return functions that take data as an input and data as an output 
def absolute_momentum(lookback_days: int, skip_days: int):
    def calculation(market:  Market):
        return market.log_return.shift(skip_days).rolling(lookback_days).sum()
    return calculation

def donchain_breakout(lookback_days: int):
    def calculation(market:  Market):
        rolling_high = market.high.rolling(lookback_days).max()
        rolling_low = market.low.rolling(lookback_days).min()
        rolling_mid = (rolling_high + rolling_low) / 2
        channel_width = (rolling_high - rolling_low).replace(0, np.nan)
        return (market.close - rolling_mid) / channel_width
    return calculation

