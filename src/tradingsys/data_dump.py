import argparse
import os
from enum import StrEnum

from .TradingSystemEnvironment import TradingSystemEnvironment

DATA_DIR = './Data'
os.makedirs(DATA_DIR, exist_ok=True)

class DumpOption(StrEnum):
    ALL = 'all'
    MARKET = 'market'
    FORECAST = 'forecast'
    POSITION_SIGNAL = 'position_signal'


def dump_market(trading_sys_env):
    trading_sys_env.period.during(trading_sys_env.market.ohlcv_data).to_csv(
        f'{DATA_DIR}/market_data.csv'
    )


def dump_forecast(trading_sys_env):
    trading_sys_env.period.during(trading_sys_env.forecast.data).to_csv(
        f'{DATA_DIR}/forecast_data.csv'
    )


def dump_position_signal(trading_sys_env):
    trading_sys_env.period.during(trading_sys_env.position_signal.data).to_csv(
        f'{DATA_DIR}/position_signal_data.csv'
    )


DUMPERS = {
    DumpOption.MARKET: dump_market,
    DumpOption.FORECAST: dump_forecast,
    DumpOption.POSITION_SIGNAL: dump_position_signal,
}


def main():
    parser = argparse.ArgumentParser(description='Dump trading system data.')
    parser.add_argument(
        '--data',
        type=DumpOption,
        choices=DumpOption,
        default=DumpOption.ALL,
        help='Data to dump (default: all).',
    )

    args = parser.parse_args()

    trading_sys_env = TradingSystemEnvironment.load()

    options = DUMPERS if args.data == DumpOption.ALL else {args.data: DUMPERS[args.data]}

    for dumper in options.values():
        dumper(trading_sys_env)


if __name__ == '__main__':
    main()