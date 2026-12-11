from typing import Callable
import numpy as np
import pandas as pd
from abc import ABC
from scipy.optimize import minimize
from tqdm import tqdm

from .util import (
    BDAYS_IN_MONTH as STEP_DAYS, 
    BDAYS_IN_YEAR as LOOKBACK_DAYS
)

SHRINKAGE = 0.5
GAP_DAYS = 5
HALFLIFE_FOLDS = 2
DECAY = 1 - 0.5 ** (1 / HALFLIFE_FOLDS)

class Solver(ABC):
    def __init__(self):
        self._optimizer: Callable[[pd.DataFrame], np.ndarray] | None = None

    @property
    def lookback(self):
        return LOOKBACK_DAYS + GAP_DAYS + STEP_DAYS

    def weights(self, two_column_df):
        if two_column_df.columns.nlevels != 2:
            raise ValueError("Expected two-level columns")

        if self._optimizer is None:
            raise RuntimeError("No optimizer configured")

        df = two_column_df.copy()

        if len(df) <= self.lookback:
            raise ValueError(f"Need more than {self.lookback} rows")

        data = {}

        for lower_col in tqdm(df.columns.get_level_values(1).unique()):
            lower_df = df.xs(lower_col, axis=1, level=1)
            previous = None
            weights = {}

            for end in range(LOOKBACK_DAYS, len(lower_df) - GAP_DAYS, STEP_DAYS):
                train = lower_df.iloc[end - LOOKBACK_DAYS:end]
                raw = pd.Series(self._optimizer(train), index=train.columns)

                w = raw if previous is None else DECAY * raw + (1 - DECAY) * previous
                w /= w.sum()

                weights[lower_df.index[end + GAP_DAYS]] = w
                previous = w

            data[lower_col] = pd.DataFrame.from_dict(weights, orient="index")

        result = pd.concat(data, axis=1)
        result.columns = result.columns.swaplevel(0, 1)
        result.columns.names = df.columns.names

        return result.reindex(columns=df.columns)


class MinimumVarianceSolver(Solver):
    def __init__(self):
        super().__init__()
        self._optimizer = minimum_forecast_variance


def minimum_forecast_variance(df):
    cov = df.cov().to_numpy()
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
    return (1 - SHRINKAGE) * w + SHRINKAGE / n