from contextlib import contextmanager

import streamlit as st
from streamlit_elements import elements, dashboard, mui

from tradingsys import TradingSystemEnvironment, TradingSystemEnvironmentMonitor

st.set_page_config(layout="wide")

trading_sys_env = TradingSystemEnvironment.load()
monitor = TradingSystemEnvironmentMonitor(trading_sys_env)
portfolio = monitor.get_portfolio()


@contextmanager
def panel(key, title):
    """A resizable card. Drag it by its title."""
    sx = {"display": "flex", "flexDirection": "column", "bgcolor": "#161B22", "color": "#E6EDF3"}
    with mui.Paper(key=key, sx=sx):
        mui.Typography(title, className="drag", sx={"px": 2, "pt": 1.5, "cursor": "grab", "fontWeight": 600})
        with mui.Box(sx={"flex": 1, "minHeight": 0}):
            yield


portfolio.controls()  # Streamlit widgets must sit outside `elements`

with elements("dashboard"):
    layout = [
        dashboard.Item("equity", 0, 0, 12, 5),   # key, x, y, width, height
        dashboard.Item("returns", 0, 5, 6, 4),
    ]
    with dashboard.Grid(layout, draggableHandle=".drag", rowHeight=100):
        with panel("equity", "Equity"):
            portfolio.equity()

        with panel("returns", "Daily log returns"):
            portfolio.log_return_hist()