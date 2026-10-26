from __future__ import annotations

from typing import Any
from tradingsys.models.forecast_combine_model import ForecastCombineModel, ForecastCombineModelDefinition

from . import MinimumForecastVarianceSolver, Solver

SOLVERS = {
    "minimum_forecast_variance": MinimumForecastVarianceSolver
}

def construct_solver(env: ForecastCombineModel) -> Solver:
    match env.definition:
        case ForecastCombineModelDefinition.OPTIMIZER:
            return _resolve_optimizer_solver(env.function_args.copy())
        case _:
            raise NotImplementedError(f"Unable to contruct combination solver: {env.definition}")

def _resolve_optimizer_solver(function_args: dict[str, Any]):
    try:
        key = function_args.pop("solver")
    except KeyError as e:
        raise KeyError(f"Failed to provide an optimization solver") from e

    try:
        solver = SOLVERS.get(key)
    except KeyError as e:
        raise KeyError(f"Unkown solver: {key}") from e

    try:
        return solver(**function_args)
    except TypeError as e:
        raise TypeError(f"Could not initialize solver: {function_args}") from e

