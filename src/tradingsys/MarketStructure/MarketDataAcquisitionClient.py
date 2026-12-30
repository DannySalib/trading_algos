from typing import Self
from tradingsys import util


from enum import StrEnum


class MarketDataAcquisitionClient(StrEnum):
  YFINANCE = "yfinance"

  @classmethod
  def from_config(cls, config: str, *, validate: bool = True) -> Self:
      from ..ValidationModels import MarketDataAcquisitionClientValidator
      return util.from_config(cls, MarketDataAcquisitionClientValidator, config, "market_daq_client", validate)


def _get_yfinance_market_data(*args, **kwargs):
    from ..yahoo_finance import get_yfinance_market_data
    return get_yfinance_market_data(*args, **kwargs)

_GETTERS = {
    MarketDataAcquisitionClient.YFINANCE: _get_yfinance_market_data,
}

def get_market_data_getter(client: MarketDataAcquisitionClient):
  try:
    return _GETTERS[client]
  except KeyError as e:
    raise KeyError(
        f"Can't find data getter for client: {client.name}"
    ) from e