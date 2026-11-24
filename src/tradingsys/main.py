from pathlib import Path 
import json 

from .TradingSystemEnvironment import TradingSystemEnvironment

def main():
    trading_sys_env = TradingSystemEnvironment.load()

    trading_sys_env.market.data.to_csv('market_data.csv')
    trading_sys_env.data_forecast.to_csv('forecast_data.csv')

if __name__ == '__main__':
    main()
