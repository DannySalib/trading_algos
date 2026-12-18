
from functools import cached_property

from .PositionSignal import PositionSignal
from .Period import Period 

class OrderManagementSystem:
    def __init__(self, 
                 position_signal: PositionSignal,
                 period: Period,
                 ):
        self._posittion_signal = position_signal
        self._period = period 

    @cached_property
    def orders(self):
        # TODO should shift with a horizon in mind (1 day for now)
        pos = self._period.during(self._posittion_signal.raw_forecast_position)
        return pos - pos.shift()
