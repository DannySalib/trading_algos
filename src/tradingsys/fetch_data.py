from __future__ import annotations

import asyncio
import logging
from typing import Callable, Mapping, Awaitable

log = logging.getLogger(__name__)

MAX_RETRIES = 3

async def fetch_data[T](
    jobs: Mapping[str, Callable[[], Awaitable[T]]],
    max_concurrent: int = 2,
) -> dict[str, T]:
    """Run blocking, zero-argument callables in worker threads.

    Every job is retried with exponential backoff. Returns {name: result} for the
    jobs that succeeded (failures are logged); raises if none did.
    """
    sem = asyncio.Semaphore(max_concurrent)

    async def run(job: Callable[[], Awaitable[T]]) -> T | None:
        async with sem:
            for attempt in range(MAX_RETRIES):
                try:
                    return await job()
                except Exception:
                    if attempt == MAX_RETRIES - 1:
                        raise
                    await asyncio.sleep(2 ** attempt)
            
    outcomes = await asyncio.gather(
        *(run(job) for job in jobs.values()), return_exceptions=True
    )

    results = {}
    for name, outcome in zip(jobs, outcomes):
        if isinstance(outcome, BaseException):
            log.warning("Failed fetching %s: %r", name, outcome)
        elif outcome is  not None:
            results[name] = outcome
        else:
            raise RuntimeError(f'None outcome for job: {name}')
            
    if not results:
        raise RuntimeError(f"All {len(jobs)} fetches failed")
    return results
