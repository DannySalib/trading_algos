
from typing import  Callable

from .Market import  Market
import pandas  as pd 

SCALAR_READY_LOOKBACK = 500
FORECAST_AVG_ABS_VALUE = 10
FORECAST_LIMIT = 20

def rc_forecast_transform(forecast_data_getter: Callable[[Market], pd.DataFrame], market:  Market) -> pd.DataFrame: 
    """ 
    Robert Carver's forecast transformation from his book:
        Systematic Trading 
    
    A trading rule produces a continuous value. I call this a signal.
    To turn it into a forecast:
        - scaled by volatility 
        - average of any forecast must be 10 
        - interval is [-20, 20] where 20 => strong sharpe performance 
    """
    df = forecast_data_getter(market)
    signal_variations = df.columns.get_level_values(1)

    vola_df = pd.concat(
        {sv: market.volatility for sv in signal_variations},
        axis=1
    ).swaplevel(0, 1, axis=1)

    df /= vola_df

    avg_abs = df.abs().expanding(SCALAR_READY_LOOKBACK).mean()
    scalar = FORECAST_AVG_ABS_VALUE / avg_abs.where(avg_abs > 0)

    return (df * scalar).clip(-FORECAST_LIMIT, FORECAST_LIMIT)