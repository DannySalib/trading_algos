
from __future__ import annotations

from pydantic import BaseModel


class SignalModel(BaseModel):
    name: str
    function_args: dict[str, int | list[int]]
    data_needs: list[str]
    warmup_rows: int = 0

    def model_post_init(self, __context) -> None:
        self.warmup_rows = _signal_warmup_rows(self.function_args)

def _signal_warmup_rows(function_args: dict[str, int | list[int]]) -> int:
    # args are either int or list of ints
    # list[ints] => variations of the same signal (a sweep like behavior)
    return sum(
        [v if isinstance(v,int) else max(v, default=0) 
        for k, v in function_args.items() 
        if k.endswith("_days")]
    )        