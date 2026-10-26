
from __future__ import annotations

from pydantic import BaseModel

from .signal_model import SignalModel
from .forecast_combine_model import ForecastCombineModel

class ForecastModel(BaseModel):
    signals: list[SignalModel]
    forecast_combine: ForecastCombineModel