from .Ticker import Ticker

from datetime import date, timedelta


class DateTicker(Ticker[[None], date | None]):
    def __init__(self, t0: date, tf: date):
        super().__init__()
        self._cur = t0
        self._tf  = tf

    def on_tick(self, *args, **kwargs) -> date | None:
        if self._cur > self._tf: return  None
        cur = self._cur
        self._cur += timedelta(days=1)
        return cur