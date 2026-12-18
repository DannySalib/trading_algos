from __future__ import annotations

from enum import StrEnum
from dataclasses import dataclass
import pandas as pd
import logging 
from typing import NewType

logger = logging.getLogger(__name__)

NASDAQ_URL = "https://www.nasdaqtrader.com/dynamic/symdir/nasdaqlisted.txt"

class PredefinedUniverse(StrEnum):
    # predefined universes must have a method that generates the list of stocks it represents
    NASDAQ = 'NASDAQ'

@dataclass
class Universe:
    universe: PredefinedUniverse | None = None 
    tickers: list[str] | None = None 

    def __post_init__(self):
        if self.tickers is not None: 
            return 
        
        if self.universe is None: 
            raise ValueError(f'Must provide a universe name or a list of tickers')
        
        try: 
            self.universe = PredefinedUniverse(self.universe)
        except ValueError: 
            raise ValueError(f'Unkown predefined universe: {self.universe}')

        try:
            self.tickers = get_tickers(self.universe)
        except (NotImplementedError, ValueError) as e:
            raise RuntimeError(f'Cannot make tickerse from universe: {e}')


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
