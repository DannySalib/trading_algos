from abc import ABC, abstractmethod

class Ticker[**T, R](ABC):
    @abstractmethod
    def on_tick(self, *args: T.args, **kwargs: T.kwargs) -> R: ... 



