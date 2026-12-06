import os 

from .TradingSystemEnvironment import TradingSystemEnvironment

DATA_DIR = './Data'
os.makedirs(DATA_DIR, exist_ok=True)
def main():
    trading_sys_env = TradingSystemEnvironment.load()

    trading_sys_env.period.during(trading_sys_env.market.data).to_csv(f'{DATA_DIR}/market_data.csv')
    trading_sys_env.period.during(trading_sys_env.forecast.data).to_csv(f'{DATA_DIR}/forecast_data.csv')
    # trading_sys_env.macro_econ.data.to_csv(f'{DATA_DIR}/macro_econ_data.csv')
    trading_sys_env.period.during(trading_sys_env.position.data).to_csv(f'{DATA_DIR}/positions_data.csv')
    trading_sys_env.performance.returns.to_csv(f'{DATA_DIR}/performance_returns.csv')
    trading_sys_env.performance.equity.to_csv(f'{DATA_DIR}/equity.csv')
if __name__ == '__main__':
    main()
