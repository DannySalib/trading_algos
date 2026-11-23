from __future__ import annotations

from datetime import date, timedelta
from functools import partial
from itertools import batched

import pandas as pd
import yfinance as yf

from .runner import fetch_data

BATCH_SIZE = 100


def _download(tickers: list[str], t0: date, tf: date) -> pd.DataFrame:
    df = yf.download(
        tickers=tickers,
        start=t0,
        end=tf + timedelta(days=1),  # yfinance's end is exclusive
        group_by="ticker",
        threads=False,
        auto_adjust=True,
        progress=False,
    )
    # yfinance reports most failures as an empty frame rather than raising,
    # so raise here to let the runner retry.
    if df.empty:
        raise RuntimeError(f"yfinance returned no data for {tickers[:3]}...")
    return df


async def yfinance_market_data_getter(
    tickers: list[str], t0: date, tf: date
) -> pd.DataFrame:
    jobs = {
        f"yfinance batch {i}": partial(_download, list(batch), t0, tf)
        for i, batch in enumerate(batched(tickers, BATCH_SIZE))
    }
    # yf.download keeps some state in module globals, so run batches one at a time.
    results = await fetch_data(jobs, max_concurrent=1)
    return pd.concat(results.values(), axis=1)
