from abc import ABC, abstractmethod
from typing import Iterable

class Broker(ABC):
    @abstractmethod
    def get_tradeable_equities(self, symbols: Iterable[str]) -> tuple[set[str], set[str]]:
        """returns a tuple containing a set of tradeable assets & a set of untradeable assets"""