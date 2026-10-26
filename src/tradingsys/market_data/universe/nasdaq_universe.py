from __future__ import annotations

import logging

import pandas as pd

from .universe_source import UniverseSource

logger = logging.getLogger(__name__)

_URL = "https://www.nasdaqtrader.com/dynamic/symdir/nasdaqlisted.txt"


class NasdaqUniverse(UniverseSource):
    def fetch_tickers(self) -> list[str]:
        logger.info("Getting tickers for NASDAQ universe...")
        df = pd.read_csv(_URL, sep="|", usecols=["Symbol", "Test Issue"])
        # Excludes the final metadata row (NaN Test Issue) and test issues
        return df.loc[df["Test Issue"] == "N", "Symbol"].dropna().tolist()
