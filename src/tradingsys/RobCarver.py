
from typing import  Callable

from .MarketData import  Market
import pandas  as pd 

def rc_forecast_transform(forecast_data_getter: Callable[[Market], pd.DataFrame], market:  Market) -> pd.DataFrame: 
    df = forecast_data_getter(market)

    print(df)
    # TODO neeed volatility data  

    # @cached_property
    # def _df(self) -> pd.DataFrame:
    #     logger.info("Computing %d forecasts", len(self._signals))
    #     vol = self._market.volatility_data
    #     df = pd.concat(
    #         {
    #             f.name: f.create_raw_signal(**{k: self._market.get(k) for k in f.data_needs}).div(vol)
    #             for f in self._signals
    #         },
    #         axis=1,
    #     )

    #     avg_abs = df.abs().expanding(AVG_ABS_MIN_PERIOD).mean()
    #     scalar = 10 / avg_abs.where(avg_abs > 0)
    #     scaled = (df * scalar).clip(-FORECAST_LIMIT, FORECAST_LIMIT)
    #     return scaled.shift(LAG_DAYS)

