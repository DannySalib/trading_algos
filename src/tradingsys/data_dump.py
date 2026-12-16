import os 

from .TradingSystemEnvironment import TradingSystemEnvironment

DATA_DIR = './Data'
os.makedirs(DATA_DIR, exist_ok=True)
def main():
    trading_sys_env = TradingSystemEnvironment.load()

    trading_sys_env.period.during(trading_sys_env.market.ohlcv_data).to_csv(f'{DATA_DIR}/market_data.csv')
    trading_sys_env.period.during(trading_sys_env.position_signal.data).to_csv(f'{DATA_DIR}/position_data.csv')
    trading_sys_env.portfolio.equity.to_csv(f'{DATA_DIR}/portfolio_equity.csv')
    trading_sys_env.portfolio.net_returns.to_csv(f'{DATA_DIR}/portfolio_net_return.csv')

    
if __name__ == '__main__':
    main()
