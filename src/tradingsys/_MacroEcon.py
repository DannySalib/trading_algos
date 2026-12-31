"""
Resources:

Linear Data Transformations Used in Economics
https://www.federalreserve.gov/pubs/feds/2001/200159/200159pap.pdf

Federal Reserve Bank of St. Louis (FRED API)
https://fred.stlouisfed.org/
"""
from __future__ import annotations

from typing import Callable, Mapping
from functools import cached_property
from enum import StrEnum
import asyncio
import logging

import numpy as np
import pandas as pd 

from .FRED import Observation, get_FRED_macro_econ_data
from .Period import Period
from . import util

log = logging.getLogger(__name__)

class MacroEconDataAcquisitionClient(StrEnum):
    FRED = "FRED"

class  MacroEcon:
  def __init__(self, macro_econ_daq_client: MacroEconDataAcquisitionClient, period: Period):
     self._client = macro_econ_daq_client
     self._period = period

  # TODO 
  @cached_property
  def data(self) -> pd.DataFrame:
      try:
          data_getter = _GETTERS[self._client]
      except KeyError as e:
          raise KeyError(
              f"Can't find data getter for client: {self._client.name}"
          ) from e

      @util.memory.cache
      def get_data(data_getter, t0, tf, schema_version):
          # schema_version only exists to invalidate stale joblib entries
          return asyncio.run(data_getter(t0, tf))

      with util.stage(log, "Macro data (no fetch lines = cached)"):
          data = get_data(
              data_getter,
              self._period.t0,
              self._period.tf,
              _CACHE_SCHEMA_VERSION,
          )
      log.info("Macro data: %d series", len(data))

      return transform_macro_econ_data(data, self._period)

  @property
  def level(self):
    return self.data.xs("level", level=1, axis=1)

  @property
  def month_over_month(self):
    return self.data.xs("mom", level=1, axis=1)

  @property
  def year_over_year(self):
    return self.data.xs("yoy", level=1, axis=1)
  
  @property
  def acceleration(self):
    return self.data.xs("acceleration", level=1, axis=1)

  @property
  def diff(self):
    return self.data.xs("diff", level=1, axis=1)

  @property
  def year_over_year_diff(self):
    return self.data.xs("yoy_diff", level=1, axis=1)

  @property
  def quarter_over_quarter(self):
    return self.data.xs("qoq", level=1, axis=1)

  @property
  def week_over_week(self):
    return self.data.xs("wow", level=1, axis=1)

class TransformationType(StrEnum):
  Level = "level"
  PctChange = "mom"
  YoY = "yoy"
  Acceleration = "acceleration"
  Diff = "diff"
  YoY_Diff = "yoy_diff"

def transform_macro_econ_data(
    data: Mapping[Observation, pd.DataFrame], period: Period
) -> pd.DataFrame:
  """Point-in-time macro data on a business-day index.

  `data[obs]` is observation-date x vintage-date (NaN = not yet released).
  Columns are a MultiIndex of (series name, transformation).
  """
  missing = [o.name for o in _MACRO_ECON_DATA_TRANSFORMATIONS if o not in data]
  if missing:
    raise ValueError(f"No FRED data was returned for: {missing}")

  bdays = pd.bdate_range(period.t0, period.tf)
  frames = {}
  for obs, transforms in _MACRO_ECON_DATA_TRANSFORMATIONS.items():
    vintages = data[obs].sort_index().sort_index(axis=1)
    frames[obs.name] = pd.DataFrame(
      {t.value: _point_in_time(vintages, _TRANSFORM_FUNCS[t], bdays) for t in transforms}
    )
  return pd.concat(frames, axis=1).sort_index()


def _point_in_time(
  vintages: pd.DataFrame,
  func: Callable[[pd.DataFrame], pd.DataFrame],
  bdays: pd.DatetimeIndex,
) -> pd.Series:
  """What a trader looking at the series on each date would have seen.

  1. Transform down every vintage column at the series' NATIVE frequency
     (monthly CPI is pct-changed month to month, never day to day).
  2. For each vintage, read the transform at the latest observation released by then.
  3. Only now put it on the daily calendar: reindex to business days, then ffill.
  """
  filled = vintages.ffill()  # gaps inside a vintage (e.g. holidays); the unreleased tail is ignored below
  transformed = func(filled)
  released = vintages.notna().to_numpy()
  last_row = released.shape[0] - 1 - released[::-1].argmax(axis=0)
  values = transformed.to_numpy(dtype=float)[last_row, np.arange(released.shape[1])]
  values = np.where(released.any(axis=0), values, np.nan)
  pit = pd.Series(values, index=vintages.columns)
  return pit.reindex(pit.index.union(bdays)).ffill().reindex(bdays)


def _one_year_ago(s: pd.DataFrame | pd.Series) -> pd.DataFrame | pd.Series:
  """Most recent observation at or before (date - 1 year), aligned to s.index.
 
  Calendar-based, so YoY works the same for daily, weekly, monthly and
  quarterly series without hard-coding a number of periods.
  """
  prior = s.reindex(index=s.index - pd.DateOffset(years=1), method="ffill")
  prior.index = s.index
  return prior
 
def _yoy(s: pd.DataFrame | pd.Series) -> pd.DataFrame | pd.Series:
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

_GETTERS = {MacroEconDataAcquisitionClient.FRED: get_FRED_macro_econ_data}
_CACHE_SCHEMA_VERSION = 2  # bump when get_FRED_macro_econ_data's return shape changes

_MACRO_ECON_DATA_TRANSFORMATIONS = {
    # Inflation
    Observation.cpi: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY, TransformationType.Acceleration],
    Observation.core_cpi: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY, TransformationType.Acceleration],
    Observation.pce: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY, TransformationType.Acceleration],
    Observation.ppi: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY, TransformationType.Acceleration],

    # Employment
    Observation.unemployment: [TransformationType.Level, TransformationType.Diff, TransformationType.YoY_Diff],
    Observation.payrolls: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY],
    Observation.initial_claims: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY],

    # Economic growth
    Observation.gdp: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY, TransformationType.Acceleration],
    Observation.industrial_production: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY, TransformationType.Acceleration],
    Observation.retail_sales: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY, TransformationType.Acceleration],

    # Monetary policy
    Observation.fed_funds: [TransformationType.Level, TransformationType.Diff, TransformationType.YoY_Diff],
    Observation.treasury_2y: [TransformationType.Level, TransformationType.Diff, TransformationType.YoY_Diff],
    Observation.treasury_10y: [TransformationType.Level, TransformationType.Diff, TransformationType.YoY_Diff],

    # Credit
    # FRED_Observation.high_yield_spread: [TransformationType.Level, TransformationType.Diff, TransformationType.YoY_Diff],
    Observation.financial_conditions: [TransformationType.Level, TransformationType.Diff],

    # Money supply
    Observation.m1: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY],
    Observation.m2: [TransformationType.Level, TransformationType.PctChange, TransformationType.YoY],
}