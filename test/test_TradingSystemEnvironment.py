import pytest
from tradingsys import TradingSystemEnvironment

@pytest.fixture(scope="module")
def env() -> TradingSystemEnvironment:
    return TradingSystemEnvironment.load()

def test_load_trading_system_environment(env):
    assert env is not None, "Failed to load trading system environment model"

def test_market_data_access(env):
    assert env.data_market is not None, "Could not access market data"

def test_market_data_period_does_not_contain_nans(env):
    assert env.data_market.notna().all().all(), "Market Data has missing data"

def test_forecast_data_period_does_not_contain_nans(env):
    assert env.data_forecast.notna().all().all(), "Forecast Data has missing data"

def test_macro_econ_data_access(env):
    assert env.data_macro_econ is not None, "Could not access macro economic data"

def test_macro_econ_data_does_not_contain_nans(env):
    assert env.data_macro_econ.notna().all().all(), "Macro Economic Data has missing data"



