
from pathlib import Path

# Helpful Constants 
BDAYS_IN_YEAR = 252
BDAYS_IN_MONTH = 23

HOLIDAY_CUSHION_FRAC = 0.05

TRADING_SYSTEM_ENVIRONMENT_LOAD_DEFAULT_PATH = Path(__file__).resolve().parent / 'tradingsysenv.json'

MEMORY_LOCATION = ".tradingsyscache"
LIVE = False

# Data Fetching 
FETCH_MAX_RETRIES = 3

LOOK_HORIZON_DAYS = 1

# BPS = 0.01 / 100 
# SEC_RATE = 20.60 / 1_000_000
# FINRA_TAF_PER_SHARE = 0.000166
# FINRA_TAF_CAP = 8.30 

# The highest the diversification multiplier can go 
DIVERSIFICATION_MULTIPLIER_MAX = 2.5

# The lookback (days) to make sure the rolling avg(abs(forecast)) is roughly 10
FORECAST_SCALAR_READY_LOOKBACK_DAYS = 500
FORECAST_AVG_ABS_VALUE = 10
# forecast goes from -20 (super strong short) to 0 (neutral) to 20 super strong long 
FORECAST_LIMIT = 20

# When dumping data, export csvs to this dir 
DATA_DUMP_DIR = './Data'

# Portfolio's target volatility 
PORTFOLIO_VOLATILITY_TARGET = 0.12
# Alpaca allows up to 4, 1 => no leverage 
PORTFOLIO_MAX_LEVERAGE = 1

SOLVER_SHRINKAGE = 0.5
#  When solving an optimization, we want a gap between training/test sets
SOLVER_GAP_DAYS = 5 
HALFLIFE_FOLDS = 2
DECAY = 1 - 0.5 ** (1 / HALFLIFE_FOLDS)
SOLVER_STEP_DAYS = BDAYS_IN_MONTH
SOLVER_LOOKBACK_DAYS = BDAYS_IN_YEAR


