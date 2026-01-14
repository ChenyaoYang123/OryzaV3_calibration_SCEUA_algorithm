from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Optional, Tuple
import os
import pandas as pd
import numpy as np
import spotpy

from .spotpy_setup import SpotpySetup

@dataclass
class SceuaResult:
    best_params: Dict[str, float]
    best_rmse: float
    results_df: pd.DataFrame

def run_sceua(setup: SpotpySetup, *, iterations: int, outdir: str,
             ngs: int = 40, kstop: int = 200, dbformat: str = "csv") -> SceuaResult:
    os.makedirs(outdir, exist_ok=True)
    dbname = os.path.join(outdir, "sceua_iterations")
    sampler = spotpy.algorithms.sceua(setup, dbname=dbname, dbformat=dbformat)

    # SPOTPY implements the SCE-UA inner loop; see README for mapping to manuscript steps.
    sampler.sample(iterations, ngs=ngs, kstop=kstop)

    results = sampler.getdata()
    df = pd.DataFrame(results)

    # SPOTPY convention: objective function stored in 'like1' for single-objective
    if "like1" not in df.columns:
        # fallback
        like_cols = [c for c in df.columns if c.startswith("like")]
        if not like_cols:
            raise RuntimeError(f"Cannot find objective columns in SPOTPY output: {df.columns.tolist()}")
        like_col = like_cols[0]
    else:
        like_col = "like1"

    df = df.sort_values(like_col, ascending=True).reset_index(drop=True)
    best = df.iloc[0]

    # parameter columns are prefixed with 'par' in SPOTPY output for csv dbformat
    par_cols = [c for c in df.columns if c.startswith("par")]
    best_params = {c.replace("par", ""): float(best[c]) for c in par_cols}
    best_rmse = float(best[like_col])

    return SceuaResult(best_params=best_params, best_rmse=best_rmse, results_df=df)
