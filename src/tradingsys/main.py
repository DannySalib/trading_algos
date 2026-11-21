from pathlib import Path 
import json 

from .TradingSystemEnvironment import TradingSystemEnvironment

DEFAULT_PATH = Path(__file__).resolve().parent / 'tradingsysenv.json'

def main():
    with open(DEFAULT_PATH, 'r', encoding='utf-8') as f:
        try:
            env_data = json.load(f)
        except FileNotFoundError as e:
            # TODO 
            ... 
    trading_sys_env = TradingSystemEnvironment(**env_data)

    print(trading_sys_env.forecast_data)

if __name__ == '__main__':
    main()
