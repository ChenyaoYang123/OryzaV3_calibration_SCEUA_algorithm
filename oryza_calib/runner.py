from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Optional, Sequence
import os
import subprocess
import pandas as pd
import numpy as np
import yaml

class BaseRunner:
    def run(self, *, params: Dict[str, float], target: str, dates: Sequence[pd.Timestamp],
            context: Dict[str, str]) -> pd.Series:
        """
        Run the model and return a Series indexed by `dates` with simulated values for `target`.

        Parameters
        ----------
        params:
            Parameter dict to apply.
        target:
            Target variable name (LAI or WAGT).
        dates:
            Dates at which to return simulated values (must match observation index).
        context:
            Additional run context (e.g., variety, treatment).
        """
        raise NotImplementedError

@dataclass
class ToyRunner(BaseRunner):
    """
    A deterministic toy runner so the repository can run end-to-end without ORYZA.
    It produces smooth curves influenced by a subset of parameters.
    """
    seed: int = 42

    def run(self, *, params: Dict[str, float], target: str, dates, context) -> pd.Series:
        rng = np.random.default_rng(self.seed)
        x = np.arange(len(dates), dtype=float)
        # Simple mechanistic-ish curve
        if target.upper() == "LAI":
            scale = float(params.get("RGRLMX", 0.009))
            base = float(params.get("RGRLMN", 0.004))
            y = (1.0 / (1.0 + np.exp(-(x - len(x)/2) * (scale*80)))) * 6.0
            y = y + base * 10.0
        else:
            ndsens = float(params.get("NDSENS", 0.5))
            amax = float(params.get("AMAXSLN0", 20.0))
            y = (1.0 - np.exp(-x / max(3.0, len(x)/4))) * (amax * 400.0) * (1.0 - 0.2*ndsens)
        # small deterministic jitter
        y = y + rng.normal(0, 0.05, size=len(y))
        return pd.Series(y, index=pd.to_datetime(dates), name="sim")

@dataclass
class OryzaConfig:
    exe_path: str
    workspace_dir: str
    control_file: str = "control.dat"
    daily_output_file: str = "res.dat"
    crop_template_file: str = ""
    crop_target_file: str = ""
    treatment_to_exp: Optional[Dict[str, str]] = None

    @staticmethod
    def from_yaml(path: str) -> "OryzaConfig":
        with open(path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        o = cfg.get("oryza", {})
        return OryzaConfig(
            exe_path=o["exe_path"],
            workspace_dir=o["workspace_dir"],
            control_file=o.get("control_file", "control.dat"),
            daily_output_file=o.get("daily_output_file", "res.dat"),
            crop_template_file=o.get("crop_template_file", ""),
            crop_target_file=o.get("crop_target_file", ""),
            treatment_to_exp=o.get("treatment_to_exp"),
        )

def _modify_crop_parameter(template_path: str, target_path: str, params: Dict[str, float]) -> None:
    # Minimal, robust replacement for scalar parameters of the form "NAME = value"
    # For table parameters, you may need to extend this parser based on your crop file structure.
    with open(template_path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    def fmt(v: float) -> str:
        # ORYZA crop files often tolerate free-format floats; keep it simple and explicit.
        return f"{float(v):.8g}"

    out_lines = []
    for line in lines:
        stripped = line.strip()
        updated = False
        for k, v in params.items():
            if stripped.startswith(k) and "=" in line:
                left, right = line.split("=", 1)
                comment = ""
                if "!" in right:
                    val_part, comment = right.split("!", 1)
                    comment = "!" + comment
                new_right = f" {fmt(v)}  {comment}".rstrip() + "\n"
                out_lines.append(left + "=" + new_right)
                updated = True
                break
        if not updated:
            out_lines.append(line)

    with open(target_path, "w", encoding="utf-8", errors="ignore") as f:
        f.writelines(out_lines)

def _parse_res_dat(path: str, target: str) -> pd.Series:
    # NOTE: You must adapt this parser to your res.dat column layout.
    # This generic implementation assumes whitespace-delimited text with a header row.
    df = pd.read_csv(path, delim_whitespace=True, engine="python")
    # Try common date columns
    for date_col in ["DATE", "Date", "date"]:
        if date_col in df.columns:
            df[date_col] = pd.to_datetime(df[date_col])
            df = df.set_index(date_col)
            break
    # If no date column exists, user must adapt parsing.
    target = target.upper()
    if target not in df.columns:
        raise KeyError(f"Target '{target}' not found in {path}. Columns={list(df.columns)[:20]}...")
    return df[target]

@dataclass
class OryzaExecutableRunner(BaseRunner):
    config: OryzaConfig

    def run(self, *, params: Dict[str, float], target: str, dates, context) -> pd.Series:
        cfg = self.config
        if not os.path.isfile(cfg.exe_path):
            raise FileNotFoundError(f"ORYZA executable not found: {cfg.exe_path}")
        if not os.path.isdir(cfg.workspace_dir):
            raise FileNotFoundError(f"ORYZA workspace not found: {cfg.workspace_dir}")

        # 1) Update crop file
        template = os.path.join(cfg.workspace_dir, cfg.crop_template_file)
        target_crop = os.path.join(cfg.workspace_dir, cfg.crop_target_file)
        _modify_crop_parameter(template, target_crop, params)

        # 2) Optionally switch experiment file by treatment (depends on your workspace)
        # Here we rely on your existing workspace conventions; modify as needed.
        # Many ORYZA setups use control.dat to point to .exp; adjust with your config if needed.

        # 3) Run ORYZA
        subprocess.run([cfg.exe_path], cwd=cfg.workspace_dir, check=True)

        # 4) Parse output and align to requested dates
        res_path = os.path.join(cfg.workspace_dir, cfg.daily_output_file)
        sim_full = _parse_res_dat(res_path, target=target)
        sim_full = sim_full[~sim_full.index.duplicated(keep="first")].sort_index()

        dates = pd.to_datetime(dates)
        out = sim_full.reindex(dates)
        return out.rename("sim")
