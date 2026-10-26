from __future__ import annotations

import logging

import pandas as pd

from ...config import CACHE_PATH
from ...models.data_acquisition_model import DataAcquisitionPlatform
from ...models.metadata_model.price_metadata_model import PriceMetaDataModel
from ...models.period_model import PeriodModel
from .data_acquisition_client import DataAcquisitionClient
from .yahoo_finance_data_acquisition import YahooFinanceDataAcquisition

_OHLC_CACHE = CACHE_PATH / "price_data.parquet"
logger = logging.getLogger(__name__)


def construct_data_acquisition_client(platform: DataAcquisitionPlatform) -> DataAcquisitionClient:
    match platform:
        case DataAcquisitionPlatform.YFINANCE:
            return YahooFinanceDataAcquisition()
        case _:
            raise NotImplementedError(f"Unrecognized Data Acquisition Platform: {platform}")


def fetch_price_history_cached(
    client: DataAcquisitionClient,
    tickers: list[str],
    period: PeriodModel,
) -> pd.DataFrame:
    try:
        meta = PriceMetaDataModel.load()
    except (FileNotFoundError, ValueError):
        meta = None

    cache_valid = (
        meta is not None
        and set(meta.tickers) == set(tickers)
        and meta.period.t0 <= period.t0
        and meta.period.tf >= period.tf
        and _OHLC_CACHE.exists()
    )

    if cache_valid:
        logger.info("Loading price data from cache: %s", _OHLC_CACHE)
        data = pd.read_parquet(_OHLC_CACHE, engine="pyarrow")
        return data.loc[pd.Timestamp(period.t0):pd.Timestamp(period.tf)]

    logger.info("Fetching price data | %d tickers | %s to %s", len(tickers), period.t0, period.tf)
    data = client.fetch_price_history(tickers, period.t0, period.tf)
    data.to_parquet(_OHLC_CACHE, engine="pyarrow")
    PriceMetaDataModel(period=period, tickers=tickers).save()
    return data
