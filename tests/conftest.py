"""Shared fixtures: synthetic market data + a fake data client so no test touches the network or disk cache."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from tradingsys.forecasting import forecast_generator as fg_module
from tradingsys.forecasting import market_data as md_module
from tradingsys.models import SysEnvModel

TICKERS = ["AAA", "BBB", "CCC"]
T0 = "2012-01-02"          # a Monday
TF = "2012-12-31"          # a Monday
MASTER_START = "2005-01-03"
MASTER_END = "2013-06-28"


def make_master_prices(
    tickers=TICKERS,
    start=MASTER_START,
    end=MASTER_END,
    seed=0,
    index=None,
) -> pd.DataFrame:
    """Random-walk OHLCV frame shaped like yfinance(group_by='ticker'): columns = (Ticker, Price)."""
    idx = index if index is not None else pd.bdate_range(start, end)
    rng = np.random.default_rng(seed)
    frames = {}
    for i, t in enumerate(tickers):
        log_ret = rng.normal(0.0003, 0.012, len(idx))
        close = 50 * np.exp(np.cumsum(log_ret))
        spread = rng.uniform(0.002, 0.02, len(idx))
        frames[t] = pd.DataFrame(
            {
                "Open": close * (1 + rng.normal(0, 0.002, len(idx))),
                "High": close * (1 + spread),
                "Low": close * (1 - spread),
                "Close": close,
                "Volume": rng.integers(2_000_000, 9_000_000, len(idx)).astype(float),
            },
            index=idx,
        )
    df = pd.concat(frames, axis=1)
    df.columns.names = ["Ticker", "Price"]
    df.index.name = "Date"
    return df


class FakeClient:
    """Serves slices of a fixed master frame, so different runs see identical historical prices."""

    def __init__(self, master: pd.DataFrame):
        self.master = master
        self.calls: list[tuple] = []

    def fetch_price_history(self, tickers, start, end):
        self.calls.append((tuple(tickers), start, end))
        cols = [c for c in self.master.columns if c[0] in tickers]
        return self.master.loc[pd.Timestamp(start):pd.Timestamp(end), cols].copy()


def make_env(
    signals=None,
    tickers=TICKERS,
    t0=T0,
    tf=TF,
    data_process=None,
) -> SysEnvModel:
    if signals is None:
        signals = [
            {
                "name": "absolute_momentum",
                "function_args": {"skip_days": 5, "lookback_days": [10, 15]},
                "data_needs": ["log_returns_close_data"],
            },
            {
                "name": "donchain_breakout",
                "function_args": {"lookback_days": [10, 15]},
                "data_needs": ["high_data", "low_data", "close_data"],
            },
        ]
    dp = {
        "drop_ipo_tickers": False,
        "drop_all_nan_tickers": False,
        "keep_close_greater_than_10": False,
        "keep_average_42d_volume_greater_than_1_million": False,
        **(data_process or {}),
    }
    return SysEnvModel.model_validate(
        {
            "period": {"t0": t0, "tf": tf},
            "data_acquisition": {"platform": "yfinance"},
            "universe": {"definition": {"type": "custom", "tickers": list(tickers)}},
            "signals": signals,
            "data_process": dp,
        }
    )


@pytest.fixture(autouse=True)
def _isolated(monkeypatch, tmp_path):
    """Never read/write the real .cache directory."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        md_module,
        "fetch_price_history_cached",
        lambda client, tickers, period: client.fetch_price_history(tickers, period.t0, period.tf),
    )


@pytest.fixture
def master() -> pd.DataFrame:
    return make_master_prices()


@pytest.fixture
def build_generator(monkeypatch, master):
    """build_generator(env=None, master=None) -> (ForecastGenerator, FakeClient)"""

    def _build(env=None, master_df=None):
        client = FakeClient(master_df if master_df is not None else master)
        monkeypatch.setattr(fg_module, "get_data_acquisition_client", lambda platform: client)
        gen = fg_module.ForecastGenerator(env or make_env())
        gen.__dict__["daq_client"] = client  # bind now; cached_property would otherwise resolve lazily
        return gen, client

    return _build
