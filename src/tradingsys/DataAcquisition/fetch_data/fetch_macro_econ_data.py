from __future__ import annotations

import os
from datetime import date
from functools import partial

import pandas as pd
import requests

from .runner import fetch_data

FRED_URL = "https://api.stlouisfed.org/fred/series/observations"

SERIES = {
    ### Inflation
    # Consumer Price Index, measuring changes in consumer prices.
    "cpi": "CPIAUCSL",
    # CPI excluding food and energy.
    "core_cpi": "CPILFESL",
    # value of goods and services purchased by, or on behalf of, U.S.
    "pce": "PCEPI",
    # Producer Price Index, measuring prices received by domestic producers.
    "ppi": "PPIACO",

    ### Employment
    # Percentage of the labor force unemployed.
    "unemployment": "UNRATE",
    # Total nonfarm employees in the US.
    "payrolls": "PAYEMS",
    # Weekly applications for unemployment insurance.
    "initial_claims": "ICSA",

    ### Economic growth
    # Real Gross Domestic Product.
    "gdp": "GDPC1",
    # Output of manufacturing, mining, and utilities.
    "industrial_production": "INDPRO",
    # Total sales at US retail businesses.
    "retail_sales": "RSAFS",

    ### Monetary policy
    # Effective overnight interbank lending rate.
    # Measures the prevailing short-term interest rate environment.
    "fed_funds": "FEDFUNDS",
    # Yield on 2-year US Treasury securities.
    "treasury_2y": "DGS2",
    # Yield on 10-year US Treasury securities.
    "treasury_10y": "DGS10",

    ### Credit
    # Yield spread between below-investment-grade corporate bonds and comparable Treasuries.
    # Measures perceived corporate credit risk and risk appetite.
    "high_yield_spread": "BAMLH0A0HYM2",
    # Broad measure of US financial conditions.
    # Captures stress across money markets, debt markets, and equity markets.
    "financial_conditions": "NFCI",

    ### Money supply
    # Narrow money supply, including currency and liquid deposits.
    # Provides insight into immediately available monetary liquidity.
    "m1": "M1SL",
    # Broader money supply, including M1 and certain savings deposits and other liquid assets.
    # Provides a broader measure of monetary liquidity.
    "m2": "M2SL",
}


def _fetch_series(series_id: str, tf: date, api_key: str) -> pd.Series:
    """One series as FRED knew it on `tf` (a real-time window of exactly [tf, tf])."""
    resp = requests.get(
        FRED_URL,
        params={
            "series_id": series_id,
            "realtime_start": tf,
            "realtime_end": tf,
            "api_key": api_key,
            "file_type": "json",
        },
        timeout=30,
    )
    if not resp.ok:
        # Not raise_for_status(): its message contains the URL, and the URL contains the key.
        raise RuntimeError(f"FRED {series_id}: HTTP {resp.status_code} {resp.text[:200]}")

    df = pd.DataFrame(resp.json()["observations"], columns=["date", "value"])
    values = pd.to_numeric(df["value"], errors="coerce")  # FRED marks missing as "."
    return pd.Series(values.to_numpy(), index=pd.to_datetime(df["date"])).dropna()


async def fred_macro_econ_data_fetcher(tf: date) -> pd.DataFrame:
    api_key = os.environ.get("FRED_API_KEY")
    if not api_key:
        raise RuntimeError("Cannot fetch macro data: FRED_API_KEY is not set in the environment.")

    jobs = {
        name: partial(_fetch_series, series_id, tf, api_key)
        for name, series_id in SERIES.items()
    }
    return pd.concat(await fetch_data(jobs), axis=1)
