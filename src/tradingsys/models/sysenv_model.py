from __future__ import annotations

from pydantic import BaseModel

from .market_data_model import MarketDataModel
from .forecast_model import ForecastModel

class PositionModel(BaseModel):
    target_volatility_pct: int 
    
class SysEnvModel(BaseModel):
    market_data: MarketDataModel
    forecast: ForecastModel
    position: PositionModel