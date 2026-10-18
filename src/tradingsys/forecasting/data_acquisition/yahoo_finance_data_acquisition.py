from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import yfinance as yf

from .data_acquisition_client import DataAcquisitionClient


class YahooFinanceDataAcquisition(DataAcquisitionClient):
    """Fetches historical OHLCV data from Yahoo Finance via yfinance."""

    def fetch_price_history(self, tickers: list[str], start: date, end: date) -> pd.DataFrame:
        # yfinance treats `end` as exclusive; push it out a day to make it inclusive.
        return yf.download(
            tickers,
            start=start,
            end=end + timedelta(days=1),
            group_by="ticker",
            threads=True,
            auto_adjust=True,
        )
