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
    "universe": {"tickers": ["SPY", "QQQ"]}  # Explicit list
    "universe": {"tickers": "NASDAQ"}        # Predefined universe
    """

    tickers: list[Ticker] | PredefinedUniverse

    @field_validator("tickers", mode="before")
    @classmethod
    def validate_tickers(cls, value):
        if isinstance(value, str):
            return check_choice(value, PredefinedUniverse)

        if not value:
            raise ValueError("must list at least one ticker")

        duplicates = [t for t, count in Counter(value).items() if count > 1]
        if duplicates:
            raise ValueError(f"lists the same ticker more than once: {', '.join(duplicates)}")

        return value