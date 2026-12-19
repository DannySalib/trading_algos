from __future__ import annotations

from pydantic import RootModel, field_validator

from ..Benchmark import BenchmarkTicker
from .BaseValidator import check_choice


class BenchmarkTickerValidator(RootModel[str]):
    """ "benchmark_ticker": "SPY" """

    @field_validator("root", mode="before")
    @classmethod
    def must_be_a_supported_benchmark(cls, value):
        return check_choice(value, BenchmarkTicker)
