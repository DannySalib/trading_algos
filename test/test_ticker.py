"""Ticker: the backtest turns each day's target weights into trades."""
from datetime import date
from decimal import Decimal

import pandas as pd

from tradingsys.StateModels.AccountState import AccountState
from tradingsys.TickerModels.BacktestPortfolioTicker import BacktestPortfolioTicker
from tradingsys.StateModels.TradeState import TradeState


def day(price, weight):
    ohlcv = pd.Series({("SPY", "Close"): price})
    return TradeState(date(2020, 1, 1), ohlcv, pd.Series({"SPY": weight}))


def updater():
    return BacktestPortfolioTicker(AccountState(cash=Decimal(1000)))


def test_equity_follows_the_price_without_trading():
    ticker = updater()
    ticker.on_tick(day(100.0, 0.5))                   # 500 in SPY
    account = ticker.on_tick(day(110.0, float("nan")))  # +10%, no signal
    assert account.equity == 1050


def test_selling_returns_cash():
    ticker = updater()
    ticker.on_tick(day(100.0, 0.5))
    account = ticker.on_tick(day(100.0, 0.0))
    assert account.cash == 1000 and account.shares["SPY"] == 0


def test_short_gains_when_the_price_falls():
    ticker = updater()
    ticker.on_tick(day(100.0, -0.5))
    account = ticker.on_tick(day(90.0, float("nan")))
    assert account.equity == 1050