from __future__ import annotations

import logging
from typing import Callable

import numpy as np
import pandas as pd

from ... import signal_functions
from ...models.signal_model import SignalModel

logger = logging.getLogger(__name__)

SignalFunction = Callable[
    [pd.DataFrame | pd.Series],
    pd.DataFrame | pd.Series,
]


class Signal:
    def __init__(self, signal: SignalModel):
        self.name = "_".join(
            [signal.name, *(f"{k}_{v}" for k, v in signal.function_args.items())]
        ).upper()
        self.data_needs = signal.data_needs
        # safe b/c of pydantic validations ahead of time
        self._signal_function: SignalFunction = getattr(signal_functions, signal.name)(
            **signal.function_args
        )

    def create_raw_signal(self, **data: pd.DataFrame | pd.Series) -> pd.DataFrame | pd.Series:
        raw = self._signal_function(**data)
        inf_mask = np.isinf(raw)
        n_inf = int(inf_mask.to_numpy().sum())
        if not n_inf:
            return raw
        logger.warning("Forecast '%s' produced %d infinite value(s); set to NaN", self.name, n_inf)
        return raw.mask(inf_mask)

    def __str__(self):
        return f"Forecast name: {self.name} needs {self.data_needs}"
