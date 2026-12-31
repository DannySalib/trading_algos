from __future__ import annotations

from enum import StrEnum
from dataclasses import dataclass
import pandas as pd
import logging 
from typing import cast

logger = logging.getLogger(__name__)

NASDAQ_URL = "https://www.nasdaqtrader.com/dynamic/symdir/nasdaqlisted.txt"

class PredefinedUniverse(StrEnum):
    # predefined universes must have a method that generates the list of stocks it represents
    NASDAQ = 'NASDAQ'
    SPY = 'SPY'

@dataclass(frozen=True)
class Universe:
    tickers: tuple[str, ...] | PredefinedUniverse

    @classmethod
    def from_config(cls, config: dict, *, validate: bool = True) -> Universe:
        if validate:
            from .ValidationModels import UniverseValidator, validate_config
            validate_config(UniverseValidator, config, source="universe")

        if config["tickers"] in PredefinedUniverse:
            universe = PredefinedUniverse(config["tickers"])
            tickers = get_tickers(universe)
        else:
            tickers = config["tickers"]

        return cls(tuple(tickers))

def get_tickers(universe: PredefinedUniverse) -> list[str]:
    # if isinstance(universe.tickers, list): return universe.tickers
    match universe:
        case PredefinedUniverse.NASDAQ: return get_NASDAQ_tickers()
        case PredefinedUniverse.SPY:    return get_SPY_tickers()
        case _: raise NotImplementedError(f'Predefined universe not implemented: {universe.name}')

def get_NASDAQ_tickers():
    logger.info("Getting tickers for NASDAQ universe...")
    df = pd.read_csv(NASDAQ_URL, sep="|", usecols=["Symbol", "Test Issue"])
    # Excludes the final metadata row (NaN Test Issue) and test issues
    tickers = df.loc[df["Test Issue"] == "N", "Symbol"].dropna().tolist()
    logger.info("NASDAQ universe: %d tickers", len(tickers))
    if tickers: return tickers 
    raise ValueError('Fetching NASDAQ tickers returned empty')

def get_SPY_tickers() -> list[str]:
    url = "https://www.ssga.com/library-content/products/fund-data/etfs/us/holdings-daily-us-en-spy.xlsx"
    logger.info("Getting tickers for SPY universe...")
    df = pd.read_excel(url, engine="openpyxl", skiprows=4)
    tickers = (
        df.loc[
            df["Name"].notna()
            & df["Ticker"].notna()
            & df["Identifier"].notna()
            & df["Ticker"].str.match(r"^[A-Z][A-Z0-9.]*$", na=False),
            "Ticker",
        ]
        .drop_duplicates()
        .sort_values()
        .tolist()
    )
    if not tickers:
        raise ValueError("Fetching SPY tickers returned empty")
    logger.info("SPY universe: %d tickers", len(tickers))
    return tickers