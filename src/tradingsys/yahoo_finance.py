from __future__ import annotations 

from itertools import batched
from datetime import date, timedelta
from functools import partial

import yfinance as yf 
import pandas as pd 

from .fetch_data import fetch_data

async def get_yfinance_market_data(
    tickers: list[str], t0: date, tf: date,
    batch_size: int = 200
) -> pd.DataFrame:

    jobs = {
        f"yfinance batch {i}": partial(
            yf.download,
            tickers=list(batch),
            start=t0,
            end=tf + timedelta(days=1),
            group_by="ticker",
            threads=False,
            auto_adjust=True,
            progress=False,
        )
        for i, batch in enumerate(batched(tickers, batch_size))
    }

    results = await fetch_data(jobs, max_concurrent=1)

    if not results or any(df.empty for df in results.values()):
        raise RuntimeError("yfinance returned no data")

    return pd.concat(results.values(), axis=1)