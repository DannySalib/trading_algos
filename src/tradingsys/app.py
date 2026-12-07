

from tradingsys import TradingSystemEnvironment, Monitor


trading_sys_env = TradingSystemEnvironment.load()


monitor = Monitor(
    trading_sys_env.portfolio
)

monitor.portfolio.equity()