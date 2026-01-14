from __future__ import annotations
from dataclasses import dataclass
from typing import List
import spotpy
from spotpy.parameter import Uniform

# Parameter bounds in the provided scripts are drawn from Ling et al. (2023).
# Here we expose them in one place for reproducibility.

def params_for_target(target: str) -> List[spotpy.parameter.Base]:
    target = target.upper()
    if target == "LAI":
        return [
            Uniform("RGRLMX", low=0.007336, high=0.010624),
            Uniform("RGRLMN", low=0.003001, high=0.004922),
            Uniform("SLATB_DVS0_00", low=0.001, high=0.01),
            Uniform("SLATB_DVS0_16", low=0.001, high=0.01),
            Uniform("SLATB_DVS0_33", low=0.001, high=0.01),
            Uniform("SLATB_DVS0_65", low=0.001, high=0.01),
            Uniform("SLATB_DVS0_79", low=0.001, high=0.01),
            Uniform("SLATB_DVS2_10", low=0.001, high=0.01),
            Uniform("SLATB_DVS2_50", low=0.001, high=0.01),
        ]
    if target in {"WAGT", "BIOMASS"}:
        return [
            Uniform("NDSENS", low=0.06432, high=0.940068),
            Uniform("AMAXSLN0", low=0.0001, high=50.0),
            Uniform("MINSLN", low=0.0001, high=0.9),
            Uniform("FSH_DVS0_43", low=0.0001, high=1.0),
            Uniform("FSH_DVS1_00", low=0.0001, high=1.0),
            Uniform("FSH_DVS2_50", low=0.0001, high=1.0),
        ]
    raise ValueError(f"Unsupported target variable: {target}. Use LAI or WAGT.")
