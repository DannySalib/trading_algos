from __future__ import annotations

import logging
from functools import cached_property

import numpy as np
import pandas as pd

from ..models.period_model import PeriodModel
from ..models.market_data_model import MarketDataModel
from .data_acquisition import DataAcquisitionClient, fetch_price_history_cached
from .data_process import DataProcess
from .data_acquisition import construct_data_acquisition_client 
from .data_process import construct_data_process
from .universe import get_universe_tickers

logger = logging.getLogger(__name__)

VOL_SPAN = 32
TRADING_DAYS = 252 

class MarketData:
    def __init__(
        self,
        daq_client: DataAcquisitionClient,
        tickers: list[str],
        period: PeriodModel,
        data_processes: list[DataProcess],
    ):
        
        self._daq_client = daq_client
        self._tickers = tickers
        self._period = period
        self._data_processes = data_processes

    @cached_property
    def data(self) -> pd.DataFrame:
        df = fetch_price_history_cached(self._daq_client, self._tickers, self._period)
        for process in self._data_processes:
            df = process(df)
        logger.info(
            "Price data ready | rows: %d | tickers kept: %d/%d",
            len(df), df.columns.get_level_values(0).nunique(), len(self._tickers),
        )
        return df

    def _price(self, field: str) -> pd.DataFrame:
        return self.data.xs(field, level="Price", axis=1)

    @cached_property
    def open_data(self) -> pd.DataFrame:
        return self._price("Open")

    @cached_property
    def high_data(self) -> pd.DataFrame:
        return self._price("High")

    @cached_property
    def low_data(self) -> pd.DataFrame:
        return self._price("Low")

    @cached_property
    def close_data(self) -> pd.DataFrame:
        return self._price("Close")

    @cached_property
    def volume_data(self) -> pd.DataFrame:
        return self._price("Volume")

    @cached_property
    def log_returns_close_data(self) -> pd.DataFrame:
        return np.log(self.close_data).diff()

    @cached_property
    def volatility_data(self) -> pd.DataFrame:
        vol = self.log_returns_close_data.ewm(span=VOL_SPAN, min_periods=VOL_SPAN).std()
        return vol.where(vol > 0)  # zero vol -> NaN, not inf

    @cached_property
    def volatility_data(self) -> pd.DataFrame:
        daily = self.log_returns_close_data.ewm(span=VOL_SPAN, min_periods=VOL_SPAN).std()
        vol = daily * np.sqrt(TRADING_DAYS)            # annualized, same units as vol_tgt_pct / 100
        return vol.where(vol > 0)                      # zero vol -> NaN, not inf

    def get(self, data_need: str) -> pd.DataFrame:
        if not isinstance(getattr(type(self), data_need, None), cached_property):
            raise AttributeError(f"Unknown data need: {data_need}")
        return getattr(self, data_need)
