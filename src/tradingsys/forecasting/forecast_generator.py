from __future__ import annotations

import logging
from functools import cached_property

import pandas as pd
from pandas.tseries.offsets import BDay

from ..config import load_env
from ..models import SysEnvModel
from ..models.period_model import PeriodModel
from . import signal
from .data_acquisition import get_data_acquisition_client
from .ohlcv import OHLCV, VOL_SPAN
from .universe import get_universe_tickers

logger = logging.getLogger(__name__)

# TODO configure these
HOLIDAY_CUSHION_ROWS = 5
AVG_ABS_MIN_PERIOD = 100
FORECAST_LIMIT = 20
LAG_DAYS = 1


class ForecastGenerator:
    def __init__(self, env: SysEnvModel | None = None):
        self._env = env or load_env()
        self._forecasts = signal.construct_signals(self._env.signals)

    @property
    def period(self) -> PeriodModel:
        return self._env.period

    @cached_property
    def warmup_rows(self) -> int:
        signal_rows = max((s.warmup_rows for s in self._env.signals), default=0)
        scalar_ready = max(signal_rows, VOL_SPAN) + AVG_ABS_MIN_PERIOD - 1  # min_periods counts the first valid row
        return scalar_ready + LAG_DAYS + HOLIDAY_CUSHION_ROWS

    @cached_property
    def padded_period(self) -> PeriodModel:
        p = self._env.period
        t0 = (pd.Timestamp(p.t0) - BDay(self.warmup_rows)).date()
        logger.info("Padded period %s to %s (%d warmup rows)", t0, p.tf, self.warmup_rows)
        return PeriodModel(t0=t0, tf=p.tf)

    @cached_property
    def daq_client(self):
        return get_data_acquisition_client(self._env.data_acquisition.platform)

    @cached_property
    def universe_tickers(self) -> list[str]:
        return get_universe_tickers(self._env.universe)

    @cached_property
    def ohlcv(self) -> OHLCV:
        return OHLCV(
            self.daq_client,
            self.universe_tickers,
            self.padded_period,
            self._env.data_process,
        )

    @cached_property
    def forecasts(self) -> pd.DataFrame:
        logger.info("Computing %d forecasts", len(self._forecasts))
        vol = self.ohlcv.volatility_data
        df = pd.concat(
            {
                f.name: f.create_raw_signal(**{k: self.ohlcv.get(k) for k in f.data_needs}).div(vol)
                for f in self._forecasts
            },
            axis=1,
        )

        avg_abs = df.abs().expanding(AVG_ABS_MIN_PERIOD).mean()
        scalar = 10 / avg_abs.where(avg_abs > 0)
        scaled = (df * scalar).clip(-FORECAST_LIMIT, FORECAST_LIMIT)

        p = self._env.period
        return scaled.shift(LAG_DAYS).loc[pd.Timestamp(p.t0):pd.Timestamp(p.tf)]
