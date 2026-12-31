from __future__ import annotations

import asyncio
import logging
import re
from time import perf_counter
from typing import Callable, Mapping, Awaitable
from .TradingSystemEnvironmentConstants import FETCH_MAX_RETRIES
log = logging.getLogger(__name__)


def _safe(e: BaseException) -> str:
    """The error as text, with API keys hidden (request errors include the URL)."""
    return re.sub(r"api_key=[^&\s'\"]+", "api_key=***", repr(e))


async def fetch_data[T](
    jobs: Mapping[str, Callable[[], Awaitable[T]]],
    max_concurrent: int = 2,
) -> dict[str, T]:
    """Run blocking, zero-argument callables in worker threads.

    Every job is retried with exponential backoff. Returns {name: result} for the
    jobs that succeeded (failures are logged); raises if none did.
    """
    sem = asyncio.Semaphore(max_concurrent)

    async def run(name: str, job: Callable[[], Awaitable[T]]) -> T | None:
        async with sem:
            for attempt in range(FETCH_MAX_RETRIES):
                try:
                    start = perf_counter()
                    result = await job()
                    log.info("Fetched %s in %.1fs", name, perf_counter() - start)
                    return result
                except Exception as e:
                    if attempt == FETCH_MAX_RETRIES - 1:
                        raise
                    log.warning("Retrying %s (attempt %d of %d failed): %s",
                                name, attempt + 1, FETCH_MAX_RETRIES, _safe(e))
                    await asyncio.sleep(2 ** attempt)
            
    outcomes = await asyncio.gather(
        *(run(name, job) for name, job in jobs.items()), return_exceptions=True
    )

    results = {}
    for name, outcome in zip(jobs, outcomes):
        if isinstance(outcome, BaseException):
            log.warning("Failed fetching %s: %s", name, _safe(outcome))
        elif outcome is not None:
            results[name] = outcome
        else:
            raise RuntimeError(f'None outcome for job: {name}')

    if not results:
        raise RuntimeError(f"All {len(jobs)} fetches failed")
    return results
