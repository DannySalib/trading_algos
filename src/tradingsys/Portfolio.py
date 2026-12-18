
from abc import ABC, abstractmethod

class Portfolio(ABC):
    def __init__(self):
        super().__init__()

    @property
    @abstractmethod
    def balance(self) -> float: ... 