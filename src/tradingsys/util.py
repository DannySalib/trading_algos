
from contextlib import contextmanager
from functools import reduce
from time import perf_counter
import pandas as pd 
import numpy as np 
from joblib import Memory

from .TradingSystemEnvironmentConstants import (
    MEMORY_LOCATION,
    BDAYS_IN_MONTH,
    BDAYS_IN_YEAR,
    LIVE
)

memory = Memory(MEMORY_LOCATION, verbose=0)
if LIVE: memory.clear(warn=True)

@contextmanager
def stage(log, name: str):
    """Log when a stage starts and how long it took."""
    log.info("%s...", name)
    start = perf_counter()
    yield
    log.info("%s done in %.1fs", name, perf_counter() - start)

def pipe(value, *funcs):
  return reduce(lambda acc, f: f(acc), funcs, value)

def from_config(cls, validator, config, source, validate):
    # imported here, not at the top: ValidationModels imports the classes that import util
    from .ValidationModels import validate_config
    if validate: validate_config(validator, config, source)
    return cls(**config) if isinstance(config, dict) else cls(config)




# TODO
"""
Regulatory fees are small but real. 

SEC and FINRA fees apply to sell orders only. 

The SEC rate is currently $20.60 per million dollars, effective April 4, 2026, 
and it resets every year. 

The FINRA TAF is $0.000166 per share, capped at $8.30 per trade. 

The CAT fee is separate and applies to both buys and sells.

Alpaca rounds fees up to the nearest penny, so many tiny daily 
trades pay more than the formula implies. 

Check Alpaca's current fee schedule before hardcoding any rate. 
"""

"""
Spread and slippage are the main cost. 

Carver measures this as the cost of a round trip, 
divided by annualized risk, in Sharpe-ratio units.

Annual cost is that figure times your annual turnover, 
and his rules are cheap for futures but not for ETFs.

Small accounts can treat costs as linear in trade count; 

impact only becomes nonlinear at size. 

I'd estimate the spread and slippage from your own Alpaca 
fills rather than from a published table. 

Daily rebalancing of a continuous vol-targeted weight mostly trades noise. 

Carver recommends position inertia (a buffer around the target),
 which he says has negligible effect on pre-cost performance,
 plus a "speed limit" on turnover. 
 
 Buffering has a theoretical basis too: optimal trading under proportional 
 costs uses a no-trade band around the target. 
"""