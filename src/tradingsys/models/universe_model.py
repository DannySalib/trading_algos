from __future__ import annotations

from typing import Literal
from enum import StrEnum
from pydantic import BaseModel

class UniverseName(StrEnum):
    NASDAQ = "NASDAQ"

class UniverseType(StrEnum):
    NAMED = "named"
    CUSTOM = "custom"

class NamedUniverseModel(BaseModel):
    type: UniverseType
    name: UniverseName

class CustomUniverseModel(BaseModel):
    type: UniverseType
    tickers: list[str]

class UniverseModel(BaseModel):
    definition: NamedUniverseModel | CustomUniverseModel
