from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple
import os
import pandas as pd

from .data import subset_obs, pivot_series
from .metrics import rmse, mae, r2
from .runner import BaseRunner
from .spotpy_setup import SpotpySetup
from .optimize import run_sceua, SceuaResult

@dataclass
class EvalMetrics:
    rmse: float
    mae: float
    r2: float

def evaluate(runner: BaseRunner, *, params: Dict[str, float], obs_df: pd.DataFrame,
             variety: str, target: str) -> EvalMetrics:
    obs_ser = pivot_series(obs_df)
    sim_ser = runner.run(params=params, target=target, dates=obs_ser.index, context={"variety": variety})
    return EvalMetrics(
        rmse=rmse(sim_ser.values, obs_ser.values),
        mae=mae(sim_ser.values, obs_ser.values),
        r2=r2(sim_ser.values, obs_ser.values),
    )

def calibrate_by_treatment(df: pd.DataFrame, runner: BaseRunner, *, variety: str, target: str,
                           calib_treatment: str, iterations: int, outdir: str,
                           ngs: int = 40, kstop: int = 200) -> Tuple[SceuaResult, Dict[str, EvalMetrics]]:
    # calibration: one N level, all phases
    calib_df = subset_obs(df, variety=variety, target=target, treatments=[calib_treatment], phases=None)
    calib_ser = pivot_series(calib_df)
    setup = SpotpySetup(runner=runner, observations=calib_ser, target=target, context={"variety": variety, "treatment": calib_treatment})
    res = run_sceua(setup, iterations=iterations, outdir=outdir, ngs=ngs, kstop=kstop)

    # evaluation on each treatment (including calib treatment for convenience)
    metrics_by_treat: Dict[str, EvalMetrics] = {}
    for t in sorted(df["treatment"].unique()):
        eval_df = subset_obs(df, variety=variety, target=target, treatments=[t], phases=None)
        if len(eval_df) == 0:
            continue
        metrics_by_treat[t] = evaluate(runner, params=res.best_params, obs_df=eval_df, variety=variety, target=target)
    return res, metrics_by_treat

def calibrate_by_phase(df: pd.DataFrame, runner: BaseRunner, *, variety: str, target: str,
                       calib_phases: Sequence[str], iterations: int, outdir: str,
                       ngs: int = 40, kstop: int = 200) -> Tuple[SceuaResult, Dict[str, EvalMetrics]]:
    calib_df = subset_obs(df, variety=variety, target=target, treatments=None, phases=list(calib_phases))
    calib_ser = pivot_series(calib_df)
    setup = SpotpySetup(runner=runner, observations=calib_ser, target=target, context={"variety": variety, "phases": "+".join(calib_phases)})
    res = run_sceua(setup, iterations=iterations, outdir=outdir, ngs=ngs, kstop=kstop)

    # evaluation on each phase (including calib phases and others)
    metrics_by_phase: Dict[str, EvalMetrics] = {}
    for ph in sorted(df["phase"].unique()):
        eval_df = subset_obs(df, variety=variety, target=target, treatments=None, phases=[ph])
        if len(eval_df) == 0:
            continue
        metrics_by_phase[ph] = evaluate(runner, params=res.best_params, obs_df=eval_df, variety=variety, target=target)
    return res, metrics_by_phase
