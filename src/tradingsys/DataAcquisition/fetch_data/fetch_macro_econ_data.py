from __future__ import annotations

import os
from datetime import date
from functools import partial
from itertools import batched

import pandas as pd
import requests

from .runner import fetch_data
from .FRED_Observation import FRED_Observation

FRED_URL = "https://api.stlouisfed.org/fred/series/observations"
MAX_VINTAGE_DATES_PER_FETCH = int(2_000 * 0.95) # 5% buffer 


async def fred_macro_econ_data_fetcher(t0: date, tf: date) -> dict[FRED_Observation, pd.Series]:
    api_key = os.environ.get("FRED_API_KEY")
    if not api_key:
        raise RuntimeError("Cannot fetch macro data: FRED_API_KEY is not set in the environment.")

    jobs = {
        obs: partial(_fetch_series, obs.value, t0, tf, api_key)
        for obs in FRED_Observation
    }
    return await fetch_data(jobs)

def _fetch_series():... # TODO 