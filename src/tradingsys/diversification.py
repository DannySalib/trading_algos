from __future__ import annotations

import pandas as pd 
import numpy as np 

from .TradingSystemEnvironmentConstants import DIVERSIFICATION_MULTIPLIER_MAX, BDAYS_IN_YEAR

# Why Blending Rules Shrinks the Forecast
# • Diversification dampens variance: 
#     Each individual trading rule is scaled so its average absolute forecast is 10 (typically capped at ±20). 
#     When you take a weighted average of multiple rules that aren't perfectly correlated, their disagreement 
#     cancels out noise and shrinks the spread of the combined forecast.
# • Position sizing gets too small: 
#     If you don't scale the combined forecast back up, your position sizes will systematically be smaller 
#     than your intended risk budget.
# • Consistency across instruments: 
#     Different instruments can have different correlation structures between rules, so without a multiplier, 
#     combined forecasts behave inconsistently across markets.

### Not point in time: df.corr() in get_diversification_multiplier uses the whole sample, 
### including the future. That is the column-108 mismatch in your output.

# def get_diversification_multiplier(df: pd.DataFrame, w: pd.DataFrame, max_dm: float = DIVERSIFICATION_MULTIPLIER_MAX) -> pd.Series:
#     """Time-varying FDM for one ticker. f, w: time x rule variations."""
#     H = df.corr().fillna(0).clip(lower=0).to_numpy().copy()
#     np.fill_diagonal(H, 1.0)
#     W = w.fillna(0).to_numpy()
#     var = ((W @ H) * W).sum(axis=1) # w'Hw per date
#     mult = 1.0 / np.sqrt(np.where(var > 0, var, np.nan))
#     return pd.Series(mult, index=df.index).clip(1.0, max_dm).fillna(1.0)

def get_diversification_multiplier(df: pd.DataFrame, w: pd.DataFrame, max_dm: float = DIVERSIFICATION_MULTIPLIER_MAX) -> pd.Series:
    """Time-varying multiplier 1 / sqrt(w'Hw). df, w: time x things being combined."""
    n = df.shape[1]

    # expanding => the correlation on date t only uses rows <= t (point in time)
    corr = df.expanding(min_periods=BDAYS_IN_YEAR).corr()
    H = corr.fillna(0).clip(lower=0).to_numpy().reshape(len(df), n, n).copy()
    H[:, np.arange(n), np.arange(n)] = 1.0

    W = w.fillna(0).to_numpy()
    var = np.einsum("ti,tij,tj->t", W, H, W)  # w'Hw per date
    mult = 1.0 / np.sqrt(np.where(var > 0, var, np.nan))
    return pd.Series(mult, index=df.index).clip(1.0, max_dm).fillna(1.0)

def get_two_lvl_col_diversification_multiplier(two_lvl_col_df: pd.DataFrame, w: pd.DataFrame, max_dm: float = DIVERSIFICATION_MULTIPLIER_MAX) -> pd.DataFrame:
    return pd.concat(
        {
            lvl0_col: get_diversification_multiplier(
                # df.xs(ticker, axis=1, level=1),
                # w.xs(ticker, axis=1, level=1),
                two_lvl_col_df[lvl0_col],
                w[lvl0_col]
            )
            for lvl0_col in two_lvl_col_df.columns.get_level_values(0).unique()
        },
        axis=1,
    )

def collapse_from_diversification(two_lvl_col_df: pd.DataFrame, w: pd.DataFrame) -> pd.DataFrame:
    dm = get_two_lvl_col_diversification_multiplier(two_lvl_col_df, w)
    return (
        two_lvl_col_df.fillna(0)
          .mul(w).T
          .groupby(level=0, sort=False)
          .sum(min_count=1).T
          .mul(dm)
    )