from __future__ import annotations

import logging
from functools import cached_property

import numpy as np
import pandas as pd

from ..models.data_process_model import DataProcessModel
from ..models.period_model import PeriodModel
from .data_acquisition import DataAcquisitionClient, fetch_price_history_cached
from .data_process import construct_data_process

logger = logging.getLogger(__name__)

VOL_SPAN = 32

class MarketData:
    def __init__(
        self,
        client: DataAcquisitionClient,
        tickers: list[str],
        period: PeriodModel,
        data_process: DataProcessModel,
    ):
        self._client = client
        self._tickers = tickers
        self._period = period
        self._data_process = data_process

    @cached_property
    def data(self) -> pd.DataFrame:
        df = fetch_price_history_cached(self._client, self._tickers, self._period)
        for process in construct_data_process(self._data_process):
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

    def get(self, data_need: str) -> pd.DataFrame:
        if not isinstance(getattr(type(self), data_need, None), cached_property):
            raise AttributeError(f"Unknown data need: {data_need}")
        return getattr(self, data_need)
