
from pydantic import BaseModel

class DataProcessModel(BaseModel):
    drop_ipo_tickers: bool 
    drop_all_nan_tickers: bool
    keep_close_greater_than_10: bool
    keep_average_42d_volume_greater_than_1_million: bool