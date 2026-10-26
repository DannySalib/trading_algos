from __future__ import annotations

import numpy as np
import pandas as pd

from abc import ABC, abstractmethod
from typing import Callable
from tqdm import tqdm


class Solver(ABC):
    def __init__(
        self,
        lookback_days: int,
        gap_days: int,
        step_days: int,
        halflife_folds: int,
    ):
        super().__init__()

        self._lookback_days = lookback_days
        self._gap_days = gap_days
        self._step_days = step_days
        self._halflife_folds = halflife_folds
        self._decay = 1 - 0.5 ** (1 / halflife_folds)

    @property
    def warmup_rows(self) -> int:
        return self._lookback_days + self._gap_days + self._step_days
    
    @abstractmethod
    def weights(
        self,
        forecast_df: pd.DataFrame,
        optimizer: Callable[[pd.DataFrame], np.ndarray],
    ) -> pd.DataFrame:
        if len(forecast_df) <= self.warmup_rows:
            raise ValueError(
                f"Need more than {self.warmup_rows} rows to solve weights, got {len(forecast_df)}"
            )

        alpha = self._decay
        tickers = forecast_df.columns.get_level_values(1).unique()
        data = {}

        for ticker in tqdm(tickers):
            df = forecast_df.xs(ticker, axis=1, level=1)
            previous = None
            ticker_weights = {}

            for end in range(
                self._lookback_days,
                len(df) - self._gap_days,
                self._step_days,
            ):
                train = df.iloc[end - self._lookback_days : end]

                raw = pd.Series(
                    optimizer(train),
                    index=train.columns,
                )

                weights = (
                    raw
                    if previous is None
                    else alpha * raw + (1 - alpha) * previous
                )
                weights /= weights.sum()

                apply_idx = end + self._gap_days
                ticker_weights[df.index[apply_idx]] = weights
                previous = weights

            data[ticker] = pd.DataFrame.from_dict(
                ticker_weights,
                orient="index",
            )

        result = pd.concat(data, axis=1)
        result.columns = result.columns.swaplevel(0, 1)
        result.columns.names = forecast_df.columns.names

        return result.reindex(columns=forecast_df.columns)