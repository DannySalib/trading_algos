from .BaseSlippageModel import BaseSlippageModel


import pandas as pd
import  numpy as np 

#https://www.stephendiehl.com/posts/slippage/
class AbdiRanaldoModel(BaseSlippageModel):
    def __init__(
        self,
        volume_impact_factor: float = 0.1,
        spread_factor: float = 0.5,
        min_slippage_bps: float = 1.0
    ):
        super().__init__(volume_impact_factor, spread_factor, min_slippage_bps)

    def estimate_market_spread(
        self,
        highs: pd.Series,
        lows: pd.Series,
        closes: pd.Series
    ) -> float:
        """
        Estimates the bid-ask spread in dollars using the Abdi-Ranaldo method.
        """
        spread = abdi_ranaldo_spread_estimator(highs, lows, closes)
        return float(spread * closes.iloc[-1])

def abdi_ranaldo_spread_estimator(
    highs: pd.Series,
    lows: pd.Series,
    closes: pd.Series
) -> float:
    """
    Abdi & Ranaldo (2017): s^2 = 4 E[(c_t - eta_t)(c_t - eta_t+1)] on log prices.
    Returns the spread as a fraction of price.
    """
    c = np.log(closes)
    eta = (np.log(highs) + np.log(lows)) / 2  # log mid-range

    squared_spread = 4 * ((c - eta) * (c - eta.shift(-1))).mean()  # last row has no t+1
    return np.sqrt(max(squared_spread, 0))
