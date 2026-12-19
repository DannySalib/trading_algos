from __future__ import annotations

from collections import Counter
from typing import Annotated, Any

from pydantic import BeforeValidator, field_validator, model_validator

from ..Universe import PredefinedUniverse
from .BaseValidator import BaseValidator, check_choice, describe


def check_ticker(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError(f'must be text like "SPY" (got {describe(value)})')
    if not value.strip():
        raise ValueError("is blank")
    if value != value.strip():
        raise ValueError(f"{value!r} has spaces around it")
    if value != value.upper():
        raise ValueError(f"{value!r} must be uppercase (did you mean {value.upper()!r}?)")
    return value


Ticker = Annotated[str, BeforeValidator(check_ticker)]


class UniverseValidator(BaseValidator):
    """
    "universe": {"tickers": ["SPY", "QQQ"]}      a list you write out, OR
    "universe": {"universe": "NASDAQ"}           a predefined universe. Not both.

    This only checks the spelling of the tickers. Whether they exist is up to yfinance.
    """
    universe: str | None = None
    tickers: list[Ticker] | None = None

    @field_validator("universe", mode="before")
    @classmethod
    def must_be_a_predefined_universe(cls, value):
        return None if value is None else check_choice(value, PredefinedUniverse)

    @field_validator("tickers")
    @classmethod
    def must_be_a_non_empty_list_without_duplicates(cls, tickers):
        if tickers is None:
            return tickers
        if not tickers:
            raise ValueError("is empty; list at least one ticker")
        duplicates = [t for t, count in Counter(tickers).items() if count > 1]
        if duplicates:
            raise ValueError(f"lists the same ticker more than once: {', '.join(duplicates)}")
        return tickers

    @model_validator(mode="after")
    def must_have_exactly_one_source_of_tickers(self):
        if self.tickers is None and self.universe is None:
            raise ValueError('give either "tickers" (a list) or "universe" (a predefined name)')
        if self.tickers is not None and self.universe is not None:
            raise ValueError('both "tickers" and "universe" are set; remove one (the system would silently ignore "universe")')
        return self
