from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st
from streamlit_elements import nivo

from .TradingSystemEnvironment import TradingSystemEnvironment
from ._Portfolio import Portfolio
from .Benchmark import Benchmark
from .Period import Period

TIMEFRAMES = {"1M": 21, "3M": 63, "1Y": 252, "5Y": 252 * 5, "All": None}

# Options shared by every chart
CHART = dict(
    colors=["#FFFFFF", "#4C9AFF"],  # portfolio, benchmark
    margin={"top": 30, "right": 20, "bottom": 50, "left": 60},
    legends=[{"anchor": "top-right", "direction": "row", "translateY": -25,
              "itemWidth": 90, "itemHeight": 20, "symbolShape": "circle"}],
    theme={
        "text": {"fill": "#C9D1D9"},
        "grid": {"line": {"stroke": "#30363D"}},
        "tooltip": {"container": {"background": "#161B22", "color": "#E6EDF3"}},
    },
    enablePoints=False,
    enableGridX=False,
    useMesh=True,
    animate=False,
)


class TradingSystemEnvironmentMonitor:
    def __init__(self, trading_sys_env: TradingSystemEnvironment):
        self._trading_sys_env = trading_sys_env

    def get_portfolio(self):
        return PortfolioMonitor(
            self._trading_sys_env.portfolio,
            self._trading_sys_env.market.benchmark,
            self._trading_sys_env.period,
        )


class PortfolioMonitor:
    def __init__(self, portfolio: Portfolio, benchmark: Benchmark, period: Period):
        self._portfolio = portfolio
        self._benchmark = benchmark
        self._period = period

    def controls(self):
        """Render the selectors. Call once, before opening `elements()`."""
        left, right = st.columns([1, 2])
        instruments = list(self._portfolio._position.data.columns)
        self._instrument = left.selectbox("Instrument", instruments, format_func=" / ".join)
        self._timeframe = right.radio("Timeframe", list(TIMEFRAMES), index=2, horizontal=True)

    def equity(self):
        equity = self._portfolio.equity[self._instrument]
        equity = equity.tail(TIMEFRAMES[self._timeframe] or len(equity))
        benchmark = self._period.during(self._benchmark.equity).reindex(equity.index)

        nivo.Line(
            data=[_series("Portfolio", equity), _series("Benchmark", benchmark)],
            xScale={"type": "time", "format": "%Y-%m-%d"},
            xFormat="time:%Y-%m-%d",
            yScale={"type": "linear", "min": "auto", "max": "auto"},
            axisBottom={"format": "%d %b %y"},
            **CHART,
        )

    def log_return_hist(self):
        returns = self._portfolio.log_return[self._instrument].dropna()
        benchmark = self._period.during(self._benchmark.log_return).dropna()

        bins = np.histogram_bin_edges(returns, bins=50)
        centers = (bins[:-1] + bins[1:]) / 2
        density = lambda x: pd.Series(np.histogram(x, bins=bins, density=True)[0], index=centers)

        nivo.Line(
            data=[_series("Portfolio", density(returns)), _series("Benchmark", density(benchmark))],
            xScale={"type": "linear", "min": "auto", "max": "auto"},
            xFormat=">-.3f",
            axisBottom={"legend": "Daily log return", "legendPosition": "middle", "legendOffset": 40},
            axisLeft={"legend": "Density", "legendPosition": "middle", "legendOffset": -50},
            enableArea=True,
            curve="monotoneX",
            **CHART,
        )


def _series(name, s):
    """Pandas Series -> nivo line data."""
    s = s.dropna().round(4)
    x = s.index.strftime("%Y-%m-%d") if isinstance(s.index, pd.DatetimeIndex) else s.index
    return {"id": name, "data": [{"x": a, "y": b} for a, b in zip(x.tolist(), s.tolist())]}