from __future__ import annotations

from pydantic import BaseModel

from .period_model import PeriodModel
from .data_acquisition_model import DataAcquisitionModel
from .universe_model import UniverseModel
from .signal_model import SignalModel
from .data_process_model import DataProcessModel

class SysEnvModel(BaseModel):
    period: PeriodModel
    data_acquisition: DataAcquisitionModel
    universe: UniverseModel
    signals: list[SignalModel]
    data_process: DataProcessModel