from pathlib import Path 
import json 
from joblib import Memory 
import asyncio 

from .TradingSystemEnvironment import TradingSystemEnvironment
from .MarketData import  Market

DEFAULT_PATH = Path(__file__).resolve().parent / 'tradingsysenv.json'

# TODO period start off by one day 

def main():
    with open(DEFAULT_PATH, 'r', encoding='utf-8') as f:
        try:
            env_data = json.load(f)
        except FileNotFoundError as e:
            # TODO 
            ... 
    trading_sys_env = TradingSystemEnvironment(**env_data)

    trading_sys_env.forecast.get_forecast_data(trading_sys_env.market)
if __name__ == '__main__':
    main()
