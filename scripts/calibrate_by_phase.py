#!/usr/bin/env python
from __future__ import annotations

import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import argparse
import os
import json

from oryza_calib.data import load_observations_csv
from oryza_calib.runner import ToyRunner, OryzaConfig, OryzaExecutableRunner
from oryza_calib.strategies import calibrate_by_phase

def main():
    p = argparse.ArgumentParser(description="SCE-UA calibration by phenology phase(s) (across N levels).")
    p.add_argument("--obs", default="data/crop_sample_observations.csv", help="Path to tidy observation CSV (default: data/crop_sample_observations.csv).")
p.add_argument("--variety", default="v1", help="Variety ID (default: v1). Note: in the manuscript, v1 corresponds to cultivar yixiangyou2115.")
    p.add_argument("--target", required=True, choices=["LAI", "WAGT"])
    p.add_argument("--calib-phases", required=True, nargs="+", help="e.g., TS SA or SA AM")
    p.add_argument("--iterations", type=int, default=200000)
    p.add_argument("--ngs", type=int, default=40)
    p.add_argument("--kstop", type=int, default=200)
    p.add_argument("--outdir", default="outputs/by_phase")
    p.add_argument("--runner", choices=["toy", "oryza"], default="toy")
    p.add_argument("--oryza-config", default=None, help="YAML path (required if --runner oryza).")
    args = p.parse_args()

    # Alias for convenience: in this public dataset, v1 corresponds to cultivar yixiangyou2115.
    if args.variety.lower() == "yixiangyou2115":
        args.variety = "v1"


    df = load_observations_csv(args.obs)

    if args.runner == "toy":
        runner = ToyRunner()
    else:
        if not args.oryza_config:
            raise SystemExit("--oryza-config is required when --runner oryza")
        cfg = OryzaConfig.from_yaml(args.oryza_config)
        runner = OryzaExecutableRunner(cfg)

    phase_tag = "+".join(args.calib_phases)
    outdir = os.path.join(args.outdir, args.variety, args.target, f"calib_{phase_tag}")
    res, metrics = calibrate_by_phase(
        df, runner,
        variety=args.variety,
        target=args.target,
        calib_phases=args.calib_phases,
        iterations=args.iterations,
        outdir=outdir,
        ngs=args.ngs,
        kstop=args.kstop,
    )

    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "best_params.json"), "w", encoding="utf-8") as f:
        json.dump(res.best_params, f, indent=2)
    with open(os.path.join(outdir, "eval_metrics.json"), "w", encoding="utf-8") as f:
        json.dump({k: vars(v) for k, v in metrics.items()}, f, indent=2)

    print("Best RMSE:", res.best_rmse)
    print("Saved:", outdir)

if __name__ == "__main__":
    main()