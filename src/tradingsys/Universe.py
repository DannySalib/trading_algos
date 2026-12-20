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

@dataclass(frozen=True)
class Universe:
    tickers: tuple[str, ...]
    universe: PredefinedUniverse | None = None

    @classmethod
    def from_config(cls, config: dict, *, validate: bool = True) -> Universe:
        from .ValidationModels import UniverseValidator, validate_config
        if validate:
            validate_config(UniverseValidator, config, source="universe")
        universe = PredefinedUniverse(config["universe"]) if config.get("universe") else None
        tickers = config.get("tickers") or get_tickers(universe) # type: ignore 
        return cls(tuple(tickers), universe)

def get_tickers(universe: PredefinedUniverse) -> list[str]:
    # if isinstance(universe.tickers, list): return universe.tickers
    match universe:
        case PredefinedUniverse.NASDAQ: return get_NASDAQ_tickers()
        case _: raise NotImplementedError(f'Predefined universe not implemented: {universe.name}')

def get_NASDAQ_tickers():
    logger.info("Getting tickers for NASDAQ universe...")
    df = pd.read_csv(NASDAQ_URL, sep="|", usecols=["Symbol", "Test Issue"])
    # Excludes the final metadata row (NaN Test Issue) and test issues
    tickers = df.loc[df["Test Issue"] == "N", "Symbol"].dropna().tolist()
    if tickers: return tickers 
    raise ValueError('Fetching NASDAQ tickers returned empty')
