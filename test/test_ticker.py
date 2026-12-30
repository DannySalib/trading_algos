"""Ticker: orders are created after the close and filled at the next day's open."""
from datetime import date
from decimal import Decimal as D

import pandas as pd

from tradingsys.SlippageModels import BaseSlippageModel
from tradingsys.StateModels.AccountState import AccountState
from tradingsys.StateModels.TradeState import TradeState
from tradingsys.TickerModels.BacktestPortfolioTicker import BacktestPortfolioTicker

NO_SIGNAL = float("nan")


def day(weight, close=100.0, open=100.0):
    bar = {"Open": open, "High": close, "Low": close, "Close": close, "Volume": 1e6}
    ohlcv = pd.DataFrame({("SPY", label): [value] for label, value in bar.items()})
    volatility = pd.DataFrame({"SPY": [0.16]})
    return TradeState(date(2020, 1, 1), ohlcv, volatility, pd.Series({"SPY": weight}))


def updater():
    # zero slippage, so the numbers below can be checked by hand
    no_slippage = BaseSlippageModel(volume_impact_factor=0, spread_factor=0, min_slippage_bps=0)
    return BacktestPortfolioTicker(AccountState(cash=D(1000)), no_slippage)


def test_orders_fill_at_the_next_open():
    ticker = updater()
    account = ticker.on_tick(day(0.5))                 # order 5 shares, nothing filled yet
    assert account.cash == 1000 and account.shares["SPY"] == 0

    account = ticker.on_tick(day(NO_SIGNAL, open=102.0))
    assert account.shares["SPY"] == 5
    assert account.cash == D("489.99")                 # 1000 - 5*102 - 0.01 CAT
    assert account.equity == D("999.99")               # traded today: valued at 102, not the close


def test_equity_follows_the_close_without_trading():
    ticker = updater()
    ticker.on_tick(day(0.5))
    ticker.on_tick(day(NO_SIGNAL))
    account = ticker.on_tick(day(NO_SIGNAL, close=110.0))
    assert account.equity == D("1049.99")


def test_selling_returns_cash_minus_fees():
    ticker = updater()
    ticker.on_tick(day(0.5))
    ticker.on_tick(day(0.0))                           # buy fills, sell order created
    account = ticker.on_tick(day(NO_SIGNAL))           # sell fills
    assert account.shares["SPY"] == 0
    assert account.cash == D("999.95")                 # buy: 0.01 CAT; sell: 0.02 SEC + 0.01 TAF + 0.01 CAT


def test_short_gains_when_the_price_falls():
    ticker = updater()
    ticker.on_tick(day(-0.5))
    ticker.on_tick(day(NO_SIGNAL))
    account = ticker.on_tick(day(NO_SIGNAL, close=90.0))
    assert account.equity == D("1049.96")
