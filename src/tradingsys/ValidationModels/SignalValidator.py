from __future__ import annotations

import inspect
from typing import Any

from pydantic import ValidationInfo, field_validator

from .. import SignalFunctions
from .BaseValidator import BaseValidator, check_choice, describe, did_you_mean

# Every signal argument is a whole number; lookbacks must also be at least 1 (rolling windows)
MINIMUM_VALUE = {"lookback_days": 1}
DEFAULT_MINIMUM_VALUE = 0


def available_signals() -> dict[str, list[str]]:
    """{'absolute_momentum': ['lookback_days', 'skip_days'], ...} straight from SignalFunctions.py"""
    return {
        name: list(inspect.signature(function).parameters)
        for name, function in inspect.getmembers(SignalFunctions, inspect.isfunction)
        if function.__module__ == SignalFunctions.__name__ and not name.startswith("_")
    }


class SignalValidator(BaseValidator):
    """
    {"name": "absolute_momentum", "args": {"skip_days": 5, "lookback_days": [64, 107, 256]}}

    name  must be a function in SignalFunctions.py
    args  must match that function's arguments; each is a whole number or a list of them
    """
    name: str
    args: dict[str, Any]

    @field_validator("name", mode="before")
    @classmethod
    def must_be_a_known_signal(cls, value):
        return check_choice(value, available_signals())

    @field_validator("args", mode="before")
    @classmethod
    def must_fit_the_signal_function(cls, args, info: ValidationInfo):
        name = info.data.get("name")
        if name is None:  # the name is wrong, that is already reported
            return args
        if not isinstance(args, dict):
            raise ValueError(f'must be an object like {{"lookback_days": 64}} (got {describe(args)})')

        expected = available_signals()[name]
        problems = [f"{key!r} is not an argument{did_you_mean(key, expected)}" for key in args if key not in expected]
        problems += [f"{key!r} is missing" for key in expected if key not in args]
        for key in expected:
            if key in args:
                problems += check_arg_values(key, args[key])

        if problems:
            raise ValueError(f"{'; '.join(problems)}. {name} takes: {', '.join(expected)}")
        return args


def check_arg_values(key: str, value: Any) -> list[str]:
    """One argument: a whole number or a non-empty list of them. Returns the problems found."""
    values = value if isinstance(value, list) else [value]
    if not values:
        return [f"{key} is an empty list"]

    minimum = MINIMUM_VALUE.get(key, DEFAULT_MINIMUM_VALUE)
    problems = []
    for i, v in enumerate(values):
        label = f"{key}[{i}]" if isinstance(value, list) else key
        if isinstance(v, bool) or not isinstance(v, int):
            problems.append(f"{label} must be a whole number (got {describe(v)})")
        elif v < minimum:
            problems.append(f"{label} must be at least {minimum} (got {v})")
    if not problems and len(set(values)) < len(values):
        problems.append(f"{key} repeats a value ({describe(value)})")
    return problems
