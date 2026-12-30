
from pathlib import Path
from decimal import Decimal

### ========= FEES ========= ###
FEE_SEC_RATE = Decimal("20.60") / Decimal("1000000")
FEE_TAF_RATE = Decimal("0.000195")
FEE_TAF_CAP = Decimal("9.79")
FEE_CAT_RATE = Decimal("0.000003")

### ========= PORTFOLIO ========= ### 
# Portfolio's target volatility 
PORTFOLIO_VOLATILITY_TARGET = 0.12
# Alpaca allows up to 4, 1 => no leverage 
PORTFOLIO_MAX_LEVERAGE = 1

### ========= Helpful Constants ========= ### 
BDAYS_IN_YEAR = 252
BDAYS_IN_MONTH = 23
HOLIDAY_CUSHION_FRAC = 0.05
TRADING_SYSTEM_ENVIRONMENT_LOAD_DEFAULT_PATH = Path(__file__).resolve().parent / 'tradingsysenv.json'
MEMORY_LOCATION = ".tradingsyscache"
LIVE = False
# When dumping data, export csvs to this dir 
DATA_DUMP_DIR = './Data'

### ========= Data Fetching ========= ###
FETCH_MAX_RETRIES = 3

### ========= PERIOD ========= ###
LOOK_HORIZON_DAYS = 1

### ========= FORECASTING ========= ###
# The highest the diversification multiplier can go 
DIVERSIFICATION_MULTIPLIER_MAX = 2.5
# The lookback (days) to make sure the rolling avg(abs(forecast)) is roughly 10
FORECAST_SCALAR_READY_LOOKBACK_DAYS = 500
FORECAST_AVG_ABS_VALUE = 10
# forecast goes from -20 (super strong short) to 0 (neutral) to 20 super strong long 
FORECAST_LIMIT = 20

### ========= OPTIMIZATION (SOLVER) ========= ###
SOLVER_SHRINKAGE = 0.5
#  When solving an optimization, we want a gap between training/test sets
SOLVER_GAP_DAYS = 5 
HALFLIFE_FOLDS = 2
DECAY = 1 - 0.5 ** (1 / HALFLIFE_FOLDS)
SOLVER_STEP_DAYS = BDAYS_IN_MONTH
SOLVER_LOOKBACK_DAYS = BDAYS_IN_YEAR


