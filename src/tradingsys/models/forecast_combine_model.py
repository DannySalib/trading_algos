from __future__ import annotations

from pydantic import BaseModel

from enum import StrEnum
from typing import Any 

class ForecastCombineModelDefinition(StrEnum):
    OPTIMIZER = "optimizer"

class ForecastCombineModel(BaseModel):
    definition: ForecastCombineModelDefinition
    function_args: dict[str, Any]
