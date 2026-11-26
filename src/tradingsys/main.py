from pathlib import Path 
import json 

from .TradingSystemEnvironment import TradingSystemEnvironment

def main():
    trading_sys_env = TradingSystemEnvironment.load()

    trading_sys_env.data_market.to_csv('market_data.csv')
    trading_sys_env.data_forecast.to_csv('forecast_data.csv')
    trading_sys_env.data_macro_econ.to_csv('macro_econ_data.csv')

if __name__ == '__main__':
    main()
