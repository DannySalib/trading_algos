from __future__ import annotations

from dataclasses import dataclass

from .MarketDataAcquisition import MarketDataAcquisition
from .MacroEconDataAcquisition import MacroEconDataAcquisition


@dataclass
class DataAcquisition:
    market: MarketDataAcquisition
    macro_econ: MacroEconDataAcquisition

    def __post_init__(self):
        self.market_data_acquisition = MarketDataAcquisition(**self.market_data_acquisition)
        self.macro_econ_data_acquisition = MacroEconDataAcquisition(**self.macro_econ_data_acquisition)