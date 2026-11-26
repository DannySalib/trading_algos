from __future__ import annotations

from enum import StrEnum
from typing import Callable, Mapping
import pandas as pd 

from .fetch_data import FRED_Observation

def transform_macro_econ_data(data: Mapping[str, pd.Series]) -> pd.DataFrame:
  """Columns are a MultiIndex of (series name, transformation)."""
  frames = {}
  for obs, transforms in _MACRO_ECON_DATA_TRANSFORMATIONS.items():
    if obs not in data:  # fetch_data tolerates partial failures
      continue
    series = data[obs].sort_index()
    frames[obs.name] = pd.DataFrame(
      {t.value: _TRANSFORM_FUNCS[t](series) for t in transforms}
    )
  return pd.concat(frames, axis=1).sort_index()


class TransformationType(StrEnum):
  Level = "level"
  PctChange = "mom"
  YoY = "yoy"
  Acceleration = "acceleration"
  Diff = "diff"
  YoY_Diff = "yoy_diff"

_MACRO_ECON_DATA_TRANSFORMATIONS = {
    # Inflation
    FRED_Observation.cpi: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY, TransformationType.Acceleration],
    FRED_Observation.core_cpi: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY, TransformationType.Acceleration],
    FRED_Observation.pce: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY, TransformationType.Acceleration],
    FRED_Observation.ppi: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY, TransformationType.Acceleration],

    # Employment
    FRED_Observation.unemployment: [TransformationType.Level, TransformationType.Diff, TransformationType.YoY_Diff],
    FRED_Observation.payrolls: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY],
    FRED_Observation.initial_claims: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY],

    # Economic growth
    FRED_Observation.gdp: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY, TransformationType.Acceleration],
    FRED_Observation.industrial_production: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY, TransformationType.Acceleration],
    FRED_Observation.retail_sales: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY, TransformationType.Acceleration],

    # Monetary policy
    FRED_Observation.fed_funds: [TransformationType.Level, TransformationType.Diff, TransformationType.YoY_Diff],
    FRED_Observation.treasury_2y: [TransformationType.Level, TransformationType.Diff, TransformationType.YoY_Diff],
    FRED_Observation.treasury_10y: [TransformationType.Level, TransformationType.Diff, TransformationType.YoY_Diff],

    # Credit
    # FRED_Observation.high_yield_spread: [TransformationType.Level, TransformationType.Diff, TransformationType.YoY_Diff],
    FRED_Observation.financial_conditions: [TransformationType.Level, TransformationType.Diff],

    # Money supply
    FRED_Observation.m1: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY],
    FRED_Observation.m2: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY],
}

def _one_year_ago(s: pd.Series) -> pd.Series:
  """Most recent observation at or before (date - 1 year), aligned to s.index.
 
  Calendar-based, so YoY works the same for daily, weekly, monthly and
  quarterly series without hard-coding a number of periods.
  """
  prior = s.reindex(s.index - pd.DateOffset(years=1), method="ffill")
  prior.index = s.index
  return prior
 
def _yoy(s: pd.Series) -> pd.Series:
  return s / _one_year_ago(s) - 1 # MoM / QoQ / WoW are all "percent change vs. the previous observation";

_TRANSFORM_FUNCS: dict[TransformationType, Callable[[pd.Series], pd.Series]] = {
  TransformationType.Level: lambda s: s,
  TransformationType.PctChange: lambda s: s.pct_change(),
  TransformationType.YoY: _yoy,
  TransformationType.Diff: lambda s: s.diff(),
  TransformationType.YoY_Diff: lambda s: s - _one_year_ago(s),
  # Change in the YoY rate (is inflation / growth speeding up or slowing down?)
  TransformationType.Acceleration: lambda s: _yoy(s).diff(),
}
