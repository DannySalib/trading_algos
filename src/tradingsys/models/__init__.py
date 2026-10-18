from __future__ import annotations

from datetime import date, timedelta
from typing import Annotated
from pydantic import AfterValidator

def _not_future(v: date) -> date:
    # TODO fix this, ran at oct 16th pulled data < oct 16, so requesting oct 17th is the same 
    if v > date.today()+timedelta(days=1):
        raise ValueError(f"Date cannot be in the future: {v}")
    return v

NotFutureDate = Annotated[date, AfterValidator(_not_future)]

from .runner_model import SysEnvModel

