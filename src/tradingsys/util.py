
from contextlib import contextmanager
from functools import reduce
from time import perf_counter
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
