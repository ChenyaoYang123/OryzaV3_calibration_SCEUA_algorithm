from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Sequence
import numpy as np
import pandas as pd
import spotpy

from .metrics import rmse
from .parameters import params_for_target
from .runner import BaseRunner

@dataclass
class SpotpySetup:
    """
    SPOTPY setup for SCE-UA optimization.

    Mapping to manuscript steps:
    (a) Initialization: SPOTPY draws parameter vectors from the prior distributions defined in `parameters.py`.
    (b) Ranking: Each vector is evaluated by RMSE; SCE-UA ranks vectors internally.
    (c) Complexes/shuffling: controlled by SCE-UA (SPOTPY implementation).
    (d) Evolution: controlled by SCE-UA (recombination/selection).
    (e) Iteration/convergence: controlled by `iterations`, `ngs`, `kstop`.
    """
    runner: BaseRunner
    observations: pd.Series
    target: str
    context: Dict[str, str]

    def __post_init__(self):
        self._params = params_for_target(self.target)

    def parameters(self):
        return self._params

    def simulation(self, vector):
        # Convert SPOTPY vector to dict
        pars = {p.name: float(v) for p, v in zip(self._params, vector)}
        sim = self.runner.run(params=pars, target=self.target, dates=self.observations.index, context=self.context)
        # SPOTPY expects array-like
        return np.asarray(sim.values, dtype=float)

    def evaluation(self):
        return np.asarray(self.observations.values, dtype=float)

    def objectivefunction(self, simulation, evaluation):
        if np.any(np.isnan(simulation)) or np.any(np.isnan(evaluation)):
            return np.nan
        return rmse(simulation, evaluation)
