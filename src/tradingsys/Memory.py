from joblib import Memory as _Memory

MEMORY_LOCATION = ".tradingsyscache"
LIVE = False

Memory = _Memory(MEMORY_LOCATION, verbose=0)
if LIVE: Memory.clear(warn=True)

