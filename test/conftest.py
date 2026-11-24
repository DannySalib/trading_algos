import pytest
from tradingsys.TradingSystemEnvironment import TradingSystemEnvironment

@pytest.fixture(scope="session")
def env():
    return TradingSystemEnvironment.load()