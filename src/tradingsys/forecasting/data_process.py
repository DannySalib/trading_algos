from __future__ import annotations

from typing import Callable

import pandas as pd

from ..models.data_process_model import DataProcessModel

DataProcess = Callable[[pd.DataFrame], pd.DataFrame]


class DataProcessStep:
    DROP_IPO = "drop_ipo_tickers"
    DROP_ALL_NAN = "drop_all_nan_tickers"
    KEEP_CLOSE_GREATER_THAN_10 = "keep_close_greater_than_10"
    KEEP_AVERAGE_42D_VOLUME_GREATER_THAN_1_MILLION = "keep_average_42d_volume_greater_than_1_million"


def construct_data_process(data_process_model: DataProcessModel) -> list[DataProcess]:
    steps = []
    for name, enabled in data_process_model:
        step = _STEPS.get(name)
        if step is None:
            raise NotImplementedError(f"Unknown processing step: {name}")
        if enabled:
            steps.append(step)
    return steps


def _price(df: pd.DataFrame, field: str) -> pd.DataFrame:
    return df.xs(field, level="Price", axis=1)


def _keep_tickers(df: pd.DataFrame, keep: pd.Series) -> pd.DataFrame:
    return df.loc[:, df.columns.get_level_values(0).isin(keep.index[keep])]


def _drop_ipo(df: pd.DataFrame) -> pd.DataFrame:
    # Only the first row is checked, so one-off NaN days later are kept and nothing is ffilled.
    # An all-NaN ticker is also dropped here, since its first row is NaN.
    return _keep_tickers(df, _price(df, "Close").iloc[0].notna())


def _drop_all_nan(df: pd.DataFrame) -> pd.DataFrame:
    return _keep_tickers(df, _price(df, "Close").notna().any())


def _keep_close_gt_10(df: pd.DataFrame) -> pd.DataFrame:
    return _keep_tickers(df, _price(df, "Close").iloc[-1] > 10)


def _keep_avg_42d_volume_gt_1_000_000(df: pd.DataFrame) -> pd.DataFrame:
    return _keep_tickers(df, _price(df, "Volume").tail(42).mean() > 1_000_000)


_STEPS: dict[str, DataProcess] = {
    DataProcessStep.DROP_IPO: _drop_ipo,
    DataProcessStep.DROP_ALL_NAN: _drop_all_nan,
    DataProcessStep.KEEP_CLOSE_GREATER_THAN_10: _keep_close_gt_10,
    DataProcessStep.KEEP_AVERAGE_42D_VOLUME_GREATER_THAN_1_MILLION: _keep_avg_42d_volume_gt_1_000_000,
}
