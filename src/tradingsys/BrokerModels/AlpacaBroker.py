from __future__ import annotations

from typing import cast, Iterable

from .Broker import Broker
from alpaca.trading.requests import GetAssetsRequest
from alpaca.trading.enums import AssetClass, AssetStatus
from alpaca.trading.client import TradingClient
from alpaca.trading.models import Asset

import os

class AlpacaBroker(Broker):
    def __init__(self, 
                 key: str | None = None, 
                 secret: str | None = None,
                 paper: bool = True):
        key     = key    or os.environ['ALPACA_PY_KEY']
        secret  = secret or os.environ['ALPACA_PY_SECRET']
        self._trading_client = TradingClient(key, secret, paper=paper)

    
    def get_tradeable_equities(self, symbols: Iterable[str]) -> tuple[set[str], set[str]]:
        """returns a tuple containing a set of tradeable assets & a set of untradeable assets"""
        symbols = set(symbols)
        assets = cast(list[Asset], self._trading_client.get_all_assets(
            GetAssetsRequest(
                asset_class=AssetClass.US_EQUITY,
                status=AssetStatus.ACTIVE,
            )
        ))
        tradable = {a.symbol for a in assets if a.tradable}
        available = symbols & tradable
        unavailable = symbols - tradable
        return available, unavailable
        