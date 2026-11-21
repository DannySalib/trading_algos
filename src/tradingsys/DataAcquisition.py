from __future__ import annotations

from datetime import date , timedelta
import asyncio 
from itertools import batched 
from typing import Callable

import pandas as pd 

BATCH_SIZE = 200 
MAX_RETRIES = 3
MAX_CONCURRENT = 2

async def fetch_yfinance_data(
    tickers: list[str],
    t0: date,
    tf: date,
):
    import yfinance as yf 
    downloader = yf.download

    kwargs = dict(
        start=t0,
        end=tf + timedelta(days=1),
        group_by="ticker",
        threads=False,
        auto_adjust=True,
        progress=False,
    )

    return await _fetch_data(downloader, kwargs, tickers)

async def _fetch_data(downloader: Callable, kwargs: dict, tickers: list[str]):
    sem = _get_sem()
    batches = list(batched(tickers, BATCH_SIZE))

    tasks = [
        _fetch_batch(downloader, batch, kwargs, sem)
        for batch in batches
    ]

    results = await asyncio.gather(*tasks, return_exceptions=True)

    dfs = []

    for batch, result in zip(batches, results):
        if isinstance(result, Exception):
            print(f"Failed batch {batch}: {result}")
            continue

        if result is not None and not result.empty:
            dfs.append(result)

    return pd.concat(dfs, axis=1)


async def _fetch_batch(downloader,batch, kwargs, sem):
    async with sem:
        return await asyncio.to_thread(
            downloader,
            batch,
            **kwargs,
        )

def _get_sem(): 
    return asyncio.Semaphore(MAX_CONCURRENT)