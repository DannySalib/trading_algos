import pytest
from tradingsys import TradingSystemEnvironment

@pytest.fixture(scope="module")
def env() -> TradingSystemEnvironment:
    return TradingSystemEnvironment.load()

# def test_not_using_memory(env):
#     from ..src.tradingsys.Memory import LIVE
#     assert LIVE

def test_load_trading_system_environment(env):
    assert env is not None, "Failed to load trading system environment model"

def test_market_data_access(env):
    assert env.market.data is not None, "Could not access market data"

def test_market_data_period_does_not_contain_nans(env):
    df = env.period.during(env.market.data)
    assert df.all().all(), "Market Data has missing data"

def test_forecast_data_access(env):
    assert env.forecast.data is not None, "Could not access forecast data"

def test_forecast_data_period_does_not_contain_nans(env):
    df = env.period.during(env.forecast.data)
    assert df.notna().all().all(), "Forecast Data has missing data"

def test_macro_econ_data_access(env):
    assert env.macro_econ.data is not None, "Could not access macro economic data"

def test_macro_econ_data_does_not_contain_nans(env):
    df = env.period.during(env.macro_econ.data)
    assert df.notna().all().all(), "Macro Economic Data has missing data"

def test_position_data_access(env):
    assert env.position.data is not None, "Could not access position data"

def test_position_data_does_not_contain_nans(env):
    df = env.period.during(env.position.data)
    assert df.notna().all().all(), "Position Data has missing data"