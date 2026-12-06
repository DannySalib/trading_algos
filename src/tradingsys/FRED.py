from __future__ import annotations

import os
from enum import StrEnum
from datetime import date
from functools import partial
from itertools import batched

import pandas as pd
import requests

from .fetch_data import fetch_data

FRED_URL = "https://api.stlouisfed.org/fred/series/observations"
# Vintage dates cover [t0, tf], but each vintage column must also carry history before t0,
# otherwise YoY / acceleration are NaN for the first ~1-2 years of the period.
OBSERVATION_LOOKBACK = pd.DateOffset(years=3)
# VINTAGE_URL = "https://api.stlouisfed.org/fred/series/vintagedates"
# MAX_VINTAGE_DATES_PER_FETCH = int(2_000 * 0.95) # 5% buffer 
# ~10 chars/date + "%2C" separator => ~13 chars. 300 dates ≈ 4 KB, well under typical 8 KB limits.
MAX_VINTAGE_DATES_PER_FETCH = 300

async def get_FRED_macro_econ_data(t0: date, tf: date) -> dict[Observation, pd.DataFrame]:
    """Per series: observation date x vintage date frame (NaN = not yet released)."""
    api_key = os.environ.get("FRED_API_KEY")
    if not api_key:
        raise RuntimeError("Cannot fetch macro data: FRED_API_KEY is not set in the environment.")

    jobs = {
        # i like the walrus operator :p
        obs: partial(_fetch_series, (series_id := obs.value), t0, tf, api_key)
        for obs in Observation
    }
    return await fetch_data(jobs)

def _fetch_series(series_id: str, t0: date, tf: date, api_key: str):
    observation_start = (pd.Timestamp(t0) - OBSERVATION_LOOKBACK).date()
    vintage_dates = pd.bdate_range(t0, tf).date.tolist()
    batched_vintage_dates = batched(vintage_dates, MAX_VINTAGE_DATES_PER_FETCH)

    frames = []
    bad_batches = []
    for batch in batched_vintage_dates:

        resp = requests.get(
            FRED_URL,
            params={
                "series_id": series_id,
                "observation_start": observation_start,
                "observation_end": tf,
                "vintage_dates": ",".join(d.isoformat() for d in batch),
                "output_type": 2,
                "api_key": api_key,
                "file_type": "json",
            },
            timeout=30,
        )

        if not resp.ok:
            raise RuntimeError(
                f"FRED {series_id}: HTTP {resp.status_code} {resp.text[:200]}"
            )

        observations = resp.json()["observations"]
        df = pd.DataFrame(observations)

        if df.empty: 
            bad_batches.extend(batch)
            continue

        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date")

        value_cols = [c for c in df.columns if c.startswith(f"{series_id}_")]
        df[value_cols] = df[value_cols].apply(pd.to_numeric, errors="coerce")

        frames.append(df[value_cols])

    # being more specific with the error here 
    if not frames:
        raise RuntimeError(f"FRED {series_id}: returned no frames")

    if bad_batches:
        raise RuntimeError(f"Fred {series_id}: {bad_batches = }")

    vintage_df = pd.concat(frames, axis=1).sort_index()
    return parse_vintage_columns(vintage_df)

def parse_vintage_columns(vintage_df: pd.DataFrame) -> pd.DataFrame:
    """Rename 'CPIAUCSL_20240102' -> Timestamp('2024-01-02'); sort by vintage."""
    out = vintage_df.copy()
    out.columns = pd.DatetimeIndex(
        pd.to_datetime(
            out.columns.str.rsplit("_", n=1).str[-1],
            format="%Y%m%d",
        ),
        name="vintage",
    )
    return out.sort_index(axis=1)

class Observation(StrEnum):
    ### Inflation
    # Seasonality Adjusted Consumer Price Index, measuring changes in consumer prices.
    cpi = "CPIAUCSL"
    # CPI excluding food and energy.
    core_cpi = "CPILFESL"
    # value of goods and services purchased by, or on behalf of, U.S.
    pce = "PCEPI"
    # Producer Price Index, measuring prices received by domestic producers.
    ppi = "PPIACO"

    ### Employment
    # Percentage of the labor force unemployed.
    unemployment = "UNRATE"
    # Total nonfarm employees in the US.
    payrolls = "PAYEMS"

    # Weekly applications for unemployment insurance.
    initial_claims =  "ICSA"

    ### Economic growth
    # Real Gross Domestic Product.
    gdp = "GDPC1"
    # Output of manufacturing, mining, and utilities.
    industrial_production = "INDPRO"
    # Total sales at US retail businesses.
    retail_sales = "RSAFS"

    ### Monetary policy
    # Effective overnight interbank lending rate.
    # Measures the prevailing short-term interest rate environment.
    fed_funds = "FEDFUNDS"
    # Yield on 2-year US Treasury securities.
    treasury_2y = "DGS2"
    # Yield on 10-year US Treasury securities.
    treasury_10y = "DGS10"

    ### Credit
    # Yield spread between below-investment-grade corporate bonds and comparable Treasuries.
    # Measures perceived corporate credit risk and risk appetite.
    # high_yield_spread = "BAMLH0A0HYM2"
    # Broad measure of US financial conditions.
    # Captures stress across money markets, debt markets, and equity markets.
    financial_conditions = "NFCI"

    ### Money supply
    # Narrow money supply, including currency and liquid deposits.
    # Provides insight into immediately available monetary liquidity.
    m1 = "M1SL"
    # Broader money supply, including M1 and certain savings deposits and other liquid assets.
    # Provides a broader measure of monetary liquidity.
    m2 = "M2SL"