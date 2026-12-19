from __future__ import annotations

from datetime import date, datetime

from pydantic import ValidationInfo, field_validator, model_validator

from .BaseValidator import BaseValidator, describe


class PeriodValidator(BaseValidator):
    """
    "period": {"t0": "2020-01-01", "tf": "2026-01-01"}

    tf may be null, which means "today" (same as Period).
    """
    t0: date
    tf: date | None

    @field_validator("t0", "tf", mode="before")
    @classmethod
    def must_be_a_yyyy_mm_dd_date(cls, value, info: ValidationInfo):
        if value is None and info.field_name == "tf":
            return None
        if isinstance(value, str):
            try:
                return datetime.strptime(value, "%Y-%m-%d").date()
            except ValueError:
                pass
        raise ValueError(f'must be a real date written "YYYY-MM-DD", e.g. "2024-01-31" (got {describe(value)})')

    @model_validator(mode="after")
    def must_run_forward_and_not_into_the_future(self):
        tf = self.tf or date.today()
        if tf < self.t0:
            raise ValueError(f"tf ({tf}) is before t0 ({self.t0}); the period must run forward in time")
        if tf > date.today():
            raise ValueError(f"tf ({tf}) is in the future, so there is no market data for it yet")
        return self
