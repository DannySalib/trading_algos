from typing import Callable
import numpy as np
import pandas as pd
from abc import ABC
from scipy.optimize import minimize
from tqdm import tqdm

from .util import memory
from .Period import Period 
from .TradingSystemEnvironmentConstants import (
    SOLVER_GAP_DAYS,
    SOLVER_SHRINKAGE,
    SOLVER_LOOKBACK_DAYS,
    SOLVER_STEP_DAYS,
    DECAY
)

class Solver(ABC):
    lookback: int = SOLVER_LOOKBACK_DAYS + SOLVER_GAP_DAYS + SOLVER_STEP_DAYS

    def __init__(self, 
                 optimizer: Callable[[pd.DataFrame], np.ndarray],
                 period: Period
                 ):
        self._optimizer = optimizer
        self._period    = period 


    def weights(self, two_lvl_col_df: pd.DataFrame) -> pd.DataFrame:
        if two_lvl_col_df.columns.nlevels != 2:
            raise ValueError("Expected two-level columns")

        original_index = two_lvl_col_df.index

        df = two_lvl_col_df.loc[self._period.to_slice()]

        if len(df) <= self.lookback:
            raise ValueError(f"Need more than {self.lookback} rows")

        data = {}

        for group in tqdm(df.columns.get_level_values(0).unique()):
            data[group] = _solve_ticker(
                df[group],  # columns = level 1 (the things being combined)
                self._optimizer,
                SOLVER_LOOKBACK_DAYS, SOLVER_GAP_DAYS, SOLVER_STEP_DAYS, DECAY, SOLVER_SHRINKAGE,
            )

        result = pd.concat(data, axis=1)      # already (level0, level1), so no swaplevel
        result.columns.names = df.columns.names

        result = result.reindex(index=original_index, method="ffill")
        return result 
        
class MinimumVarianceSolver(Solver):
    def __init__(self, period: Period):
        super().__init__(
            optimizer=minimum_forecast_variance,
            period=period
        )

def minimum_forecast_variance(df):
    # cov = df.cov().to_numpy()
    cov = df.corr().fillna(0).to_numpy().copy()
    np.fill_diagonal(cov, 1.0)
    n = len(cov)

    result = minimize(
        lambda w: w @ cov @ w,
        np.full(n, 1 / n),
        jac=lambda w: 2 * cov @ w,
        method="SLSQP",
        bounds=[(0, None)] * n,
        constraints={"type": "eq", "fun": lambda w: w.sum() - 1},
    )

    if not result.success:
        raise RuntimeError(result.message)

    w = result.x / result.x.sum()
    return (1 - SOLVER_SHRINKAGE) * w + SOLVER_SHRINKAGE / n

@memory.cache
def _solve_ticker(lower_df, optimizer, lookback_days, gap_days, step_days, decay, shrinkage):
    # `shrinkage` is unused here; it's only in the signature so changing it busts the cache
    previous = None
    weights = {}

    lower_df = lower_df.dropna()  # start at the first row where every column has a value
    for end in range(lookback_days, len(lower_df) - gap_days, step_days):
        train = lower_df.iloc[end - lookback_days:end]
        raw = pd.Series(optimizer(train), index=train.columns)

        w = raw if previous is None else decay * raw + (1 - decay) * previous
        w /= w.sum()

        weights[lower_df.index[end + gap_days]] = w
        previous = w

    return pd.DataFrame.from_dict(weights, orient="index")