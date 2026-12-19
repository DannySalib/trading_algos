"""
Shared pieces for every validator in this folder.

    validate_config(SomeValidator, data, source="tradingsysenv.json")

checks `data` (the parsed json) and raises ONE ConfigError that lists every problem found,
each with the path to the bad value, e.g.  signals[1].args: 'lookbak_days' is not ...
"""
from __future__ import annotations

import difflib
import json
from typing import Any, Iterable

from pydantic import BaseModel, ValidationError, model_validator


class ConfigError(ValueError):
    """The configuration is wrong. The message says what, and where."""


def validate_config(validator: type[BaseModel], data: Any, source: str = "config"):
    try:
        return validator.model_validate(data)
    except ValidationError as e:
        raise ConfigError(_format_problems(e, source)) from None  # hide pydantic's traceback noise


class BaseValidator(BaseModel):
    """Base for validators of json objects: rejects non-objects and misspelled keys."""

    @model_validator(mode="before")
    @classmethod
    def reject_unknown_keys(cls, data: Any):
        allowed = list(cls.model_fields)
        if not isinstance(data, dict):
            raise ValueError(f"must be an object with keys: {', '.join(allowed)} (got {describe(data)})")

        unknown = [key for key in data if key not in allowed]
        if unknown:
            found = "; ".join(f"unknown key {key!r}{did_you_mean(key, allowed)}" for key in unknown)
            raise ValueError(f"{found}. Allowed keys: {', '.join(allowed)}")
        return data


def check_choice(value: Any, choices: Iterable[str]) -> str:
    """Return value if it is one of choices, otherwise explain what the choices are."""
    choices = [str(c) for c in choices]
    if not isinstance(value, str):
        raise ValueError(f"must be text, one of: {', '.join(choices)} (got {describe(value)})")
    if value not in choices:
        raise ValueError(f"{value!r} is not supported{did_you_mean(value, choices)}. Choose one of: {', '.join(choices)}")
    return value


def did_you_mean(value: str, options: list[str]) -> str:
    by_lowercase = {o.lower(): o for o in options}  # so 'fred' finds 'FRED'
    close = difflib.get_close_matches(str(value).lower(), by_lowercase, n=1)
    return f" (did you mean {by_lowercase[close[0]]!r}?)" if close else ""


def describe(value: Any) -> str:
    """A value as the person editing the json would recognise it: 5, "abc", true, null, a list, an object"""
    if isinstance(value, list): return "a list"
    if isinstance(value, dict): return "an object"
    text = json.dumps(value, default=repr)
    return text if len(text) <= 40 else text[:37] + "..."


def _format_problems(error: ValidationError, source: str) -> str:
    problems = error.errors()
    lines = [f"{source} has {len(problems)} problem{'s' if len(problems) > 1 else ''}:"]
    for i, problem in enumerate(problems, start=1):
        lines.append(f"  {i}. {_path(problem['loc'])}: {_message(problem)}") #type: ignore
    return "\n".join(lines)


def _path(loc: tuple) -> str:
    """('signals', 1, 'args') -> 'signals[1].args'"""
    path = ""
    for part in loc:
        if isinstance(part, int): path += f"[{part}]"
        else: path += f".{part}" if path else str(part)
    return path or "(top level)"


def _message(problem: dict) -> str:
    if problem["type"] == "missing":
        return "required key is missing"
    if problem["type"] == "value_error":  # raised by our own validators, already written to be read
        return problem["msg"].removeprefix("Value error, ")
    return f"{problem['msg']} (got {describe(problem['input'])})"  # pydantic's built-in type checks
