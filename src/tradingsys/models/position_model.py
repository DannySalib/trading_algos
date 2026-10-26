from __future__ import annotations

from pydantic import BaseModel

class PositionModel(BaseModel):
    target_volatility_pct: int 