

from .Portfolio import Portfolio 
import streamlit as st


class Monitor:
    def __init__(self, portfolio: Portfolio):
        self._portfolio = portfolio 

    @property
    def portfolio(self):
        return PortfolioMonitor(
            self._portfolio
        )

class PortfolioMonitor(Monitor):
    def __init__(self, portfolio):
        super().__init__(portfolio)

    def equity(self):
        df = self._portfolio.equity.copy()
        df.columns = ["_".join(col) for col in df.columns]
        selected = st.selectbox("Strategy", df.columns)
        st.line_chart(df[selected])
        # st.line_chart(df[self._portfolio.benchmark_ticker.name])