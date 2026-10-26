
from pydantic import BaseModel

from .period_model import PeriodModel
from .data_acquisition_model import DataAcquisitionModel
from .universe_model import UniverseModel
from .data_process_model import DataProcessModel

class MarketDataModel(BaseModel):
    period: PeriodModel
    data_acquisition: DataAcquisitionModel
    universe: UniverseModel
    data_process: DataProcessModel