
from __future__ import annotations

from datetime import date, timedelta, datetime
from dataclasses import dataclass
import pandas  as pd 

from .TradingSystemEnvironmentConstants import (
    LOOK_HORIZON_DAYS
)
DT_FMT = "%Y-%m-%d"


@dataclass(frozen=True)
class Period:
    t0: date
    tf: date

    @classmethod
    def from_config(cls, config: dict, *, validate: bool = True) -> Period:
        from .ValidationModels import PeriodValidator, validate_config
        if validate:
            validate_config(PeriodValidator, config, source="period")
        return cls(convert_to_date(config["t0"]), convert_to_date(config["tf"]))

    def to_slice(self):
        return slice(pd.Timestamp(ts_input=self.t0), pd.Timestamp(ts_input=self.tf))

    def padded(self, lookback: int) -> Period:
        "returns period [t0-lookback, tf]"
        t0 = roll_to_latest_bday(self.t0 - timedelta(days=lookback))
        return Period(t0, self.tf)

    def during(self, df: pd.DataFrame):
        return df.loc[self.to_slice()]

    def pit(self, df: pd.DataFrame):
        return df.shift(periods=LOOK_HORIZON_DAYS)

    def to_series(self):
        return pd.date_range(
            start=self.t0,
            end=self.tf,
            freq="B"
        )

    def __repr__(self):
        return f"[{self.t0.strftime(DT_FMT)}, {self.tf.strftime(DT_FMT)}]"


def convert_to_date[T](t: T) -> date:
    if isinstance(t, date): return t

    if t is None: return date.today()

    if isinstance(t, str):
        try:
            return datetime.strptime(t, "%Y-%m-%d").date()
        except ValueError as e:
            raise ValueError(f'Could not convert date: {e}')
    
    # unexcpected dtype
    raise ValueError(f'Cannot convert {type(t).__name__} to date.')

def roll_to_latest_bday(d: date) -> date:
    # Subtract 1 day if Saturday (5), 2 days if Sunday (6), else 0
    offset = max(0, d.weekday() - 4)
    return d - timedelta(days=offset)