from __future__ import annotations

from dataclasses import dataclass

from .MarketDataAcquisition import MarketDataAcquisition
from .MacroEconDataAcquisition import MacroEconDataAcquisition

@dataclass
class DataAcquisition:
    market: MarketDataAcquisition
    macro_econ: MacroEconDataAcquisition

    def __post_init__(self):
        self.market = MarketDataAcquisition(**self.market)
        self.macro_econ = MacroEconDataAcquisition(**self.macro_econ)