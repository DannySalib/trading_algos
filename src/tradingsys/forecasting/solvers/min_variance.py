from __future__ import annotations

from .solver import Solver
import pandas as pd 
import numpy as np
from scipy.optimize import minimize

SHRINKAGE = 0.5
class MinimumForecastVarianceSolver(Solver):
    def __init__(self, lookback_days, gap_days, step_days, halflife_folds):
        super().__init__(lookback_days, gap_days, step_days, halflife_folds)

    def weights(self, forecast_df):
        return super().weights(forecast_df, minimum_forecast_variance)

def minimum_forecast_variance(df: pd.DataFrame) -> np.ndarray:
    cov = df.corr().to_numpy()
    n = cov.shape[0]

    def objective(w):
        return w @ cov @ w

    def jacobian(w):
        return 2 * cov @ w

    result = minimize(
        objective,
        np.full(n, 1 / n),
        jac=jacobian,
        method="SLSQP",
        bounds=[(0, None)] * n,
        constraints={"type": "eq", "fun": lambda w: w.sum() - 1},
    )

    if not result.success:
        raise RuntimeError(result.message)

    w = result.x / result.x.sum()

    return (1 - SHRINKAGE) * w + SHRINKAGE / n

