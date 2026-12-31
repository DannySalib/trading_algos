import argparse
import os
from enum import StrEnum
import logging

from . import util
from .TradingSystemEnvironment import TradingSystemEnvironment
from .TradingSystemEnvironmentConstants import DATA_DUMP_DIR

log = logging.getLogger("tradingsys.data_dump")  # __name__ is "__main__" under -m

os.makedirs(DATA_DUMP_DIR, exist_ok=True)

class DumpOption(StrEnum):
    ALL = 'all'
    MARKET = 'market'
    FORECAST = 'forecast'
    POSITION_SIGNAL = 'position_signal'
    BACKTEST = 'backtest'
    BENCHMARK = 'benchmark'

def dump_market(trading_sys_env):
    trading_sys_env.period.during(trading_sys_env.market.ohlcv_data).to_csv(
        f'{DATA_DUMP_DIR}/market_data.csv'
    )

def dump_forecast(trading_sys_env):
    trading_sys_env.forecast.dump_data().to_csv(
        f'{DATA_DUMP_DIR}/forecast_data.csv'
    )

def dump_position_signal(trading_sys_env):
    trading_sys_env.period.during(trading_sys_env.position_signal.dump_data()).to_csv(
        f'{DATA_DUMP_DIR}/position_signal_data.csv'
    )

def dump_backtest(trading_sys_env: TradingSystemEnvironment):
    trading_sys_env.simulate_equity().to_csv(
        f'{DATA_DUMP_DIR}/backtest_equity.csv'
    )

def dump_benchmark(trading_sys_env: TradingSystemEnvironment):
    trading_sys_env.market.benchmark.equity.to_csv(
        f'{DATA_DUMP_DIR}/benchmark_equity.csv'
    )

DUMPERS = {
    DumpOption.MARKET: dump_market,
    DumpOption.FORECAST: dump_forecast,
    DumpOption.POSITION_SIGNAL: dump_position_signal,
    DumpOption.BACKTEST: dump_backtest,
    DumpOption.BENCHMARK: dump_benchmark,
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

    log.debug("Loading Trading System Environment")
    trading_sys_env = TradingSystemEnvironment.load(validate=False)

    options = DUMPERS if args.data == DumpOption.ALL else {args.data: DUMPERS[args.data]}

    for name, dumper in options.items():
        with util.stage(log, f"Dumping {name} to {DATA_DUMP_DIR}"):
            dumper(trading_sys_env)


if __name__ == '__main__':
    main()