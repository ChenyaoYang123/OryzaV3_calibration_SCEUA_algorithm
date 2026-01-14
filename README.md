# ORYZA v3 calibration with SPOTPY SCE-UA (public reproducibility package)

This repository provides **reproducible Python scripts** that implement the SCE-UA (Shuffled Complex Evolution – University of Arizona)
parameter estimation workflow described in the manuscript, using **SPOTPY** as the optimization backend.

It is designed to support the two calibration strategies used in the study:

1. **Calibration by individual N level across phenology phases**
   - Calibrate on one N level (e.g., N0) using observations pooled across phases (TS/SA/AM), then evaluate on the remaining N levels.

2. **Calibration by individual phenology phase(s) across N levels**
   - Calibrate on selected phase(s) pooled across N levels, then evaluate on held-out phase(s) (single-phase and two-phase fits).

## What is included / not included

### Included
- ✅ Reproducible **SCE-UA** optimization setup via **SPOTPY** (objective function = RMSE).
- ✅ Parameter bounds and optimization hyperparameters exposed via command-line arguments.
- ✅ Public entry-point scripts for the two calibration strategies.
- ✅ A minimal **example observation dataset**: `data/crop_sample_observations.csv`.
- ✅ A **toy runner** (no ORYZA required) so the pipeline can run end-to-end on any machine.
- ✅ An **ORYZA executable runner wrapper** (optional) that can call a local ORYZA installation.

### Not included
- ❌ ORYZA model binaries and proprietary input files are **not distributed** here.
- ❌ Your ORYZA **workspace** (control/experiment/weather/soil/crop files) is **not distributed** here.
- Where to obtain ORYZA v3
```This repository does not distribute ORYZA binaries or proprietary input files. Please obtain ORYZA v3 from the official source 
associated with the ORYZA model distribution (e.g., IRRI / Wageningen University & Research distribution channels, or the provider 
referenced in the ORYZA documentation used by your institution). If your institution provides an internal distribution or licensed package, 
please follow your local installation instructions.```

## Installation

```bash
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
```


## Entry-point scripts (what to run)


- `scripts/calibrate_by_treatment.py`  
  Strategy (1): **calibration by individual N level across phenology phases**.

- `scripts/calibrate_by_phase.py`  
  Strategy (2): **calibration by individual phenology phase(s) across N levels** (single-phase and two-phase fits).


## Data format

The example dataset is tidy (one row = one observation):

- `date` (YYYY-MM-DD)
- `variety` (e.g., yixiangyou2115)
- `treatment` (e.g., N0, N1, N2, N3)
- `phase` (TS, SA, AM)
- `variable` (LAI or WAGT)
- `value` (float)

## What users run (entry scripts)

Users typically run the following scripts:

- `scripts/calibrate_by_treatment.py`: Strategy 1 — calibrate by N treatment across phenology phases.
- `scripts/calibrate_by_phase.py`: Strategy 2 — calibrate by phenology phase(s) across N levels.

Notes:
- The public example dataset contains **one cultivar**. In the observation file it is labeled as **`v1`**, which corresponds to cultivar **`yixiangyou2115`** in the manuscript.
- Phenology-phase labels (TS/SA/AM) are already provided in `data/crop_sample_observations.csv`.


## Quick start (toy runner)

### Strategy 1: calibrate by N level (across phases)
```bash
python scripts/calibrate_by_treatment.py \
  --obs data/crop_sample_observations.csv \
  --variety yixiangyou2115 \
  --target LAI \
  --calib-treatment N0 \
  --iterations 2000
```

### Strategy 2: calibrate by phase(s) (across N levels)
```bash
python scripts/calibrate_by_phase.py \
  --obs data/crop_sample_observations.csv \
  --variety yixiangyou2115 \
  --target WAGT \
  --calib-phases AM \
  --iterations 2000
```

Notes:
- 

## Running with ORYZA

If you have ORYZA v3 available locally, create a YAML config from `configs/example_oryza_config.yaml`
and run with:

```bash
python scripts/calibrate_by_treatment.py \
  --obs data/your_observations.csv \
  --variety v1 \
  --target LAI \
  --calib-treatment N0 \
  --runner oryza \
  --oryza-config configs/your_oryza_config.yaml \
  --iterations 200000 \
  --ngs 40 --kstop 200
```
**Notes**
- The ORYZA runner calls an external executable and parses the output file to extract LAI/WAGT on the requested dates.
- You may need to adjust the ORYZA output parsing to match your workspace output layout.
- Minimal checklist (to run with ORYZA v3):
```Before running with --runner oryza, please confirm the following items. If any item is missing, the script will fail early (e.g., “file not found”).

--A. ORYZA executable：You have an ORYZA v3 executable on your machine, e.g. Windows: ORYZA3.exe; Linux/macOS: the corresponding ORYZA binary if available
You know its absolute path, e.g. /path/to/ORYZA3.exe, and it is runnable (double-click or command-line run).

--B. ORYZA workspace directory: Prepare a workspace directory that ORYZA can run in (this repo does not ship it). Your workspace should contain, at minimum:
A control file (e.g., control.dat) that ORYZA uses to start a run.
All input files referenced by the control/experiment files, typically including:weather file(s),soil file(s),management/experiment file(s) (often .exp, if your setup uses them)
and crop file(s) (often .crp).
ORYZA can produce a daily output file in this workspace (e.g., res.dat) after a run.
Quick sanity check (recommended):
Run ORYZA once manually in this workspace and confirm that the expected daily output file (e.g., res.dat) is created/updated.

--C. Crop parameter file handling (template → target)
This repo’s ORYZA wrapper updates crop parameters by editing a crop file before each run:crop_template_file exists in your workspace (e.g., *_copy.crp);
crop_target_file is the crop file that ORYZA actually reads during simulation (or is referenced by your control/experiment setup).
It is acceptable for the script to overwrite crop_target_file during optimization (recommended: keep a template and write to a separate target file).

--D. Optional: treatment switching (only if you use different exp files per N level).If your ORYZA workspace uses different experiment files for N treatments:
The experiment files exist (e.g., N0.exp, N1.exp, N2.exp, N3.exp).Your workspace/control logic supports switching to the correct experiment file for each treatment.
You filled treatment_to_exp in the YAML accordingly.If your workspace does not use separate .exp files per treatment, you can leave treatment_to_exp empty and ignore this part (you may need minor customization depending on your control-file conventions).

--E. YAML configuration (required)
Create configs/your_oryza_config.yaml by copying configs/example_oryza_config.yaml and edit:
exe_path: absolute path to ORYZA executable (e.g., /path/to/ORYZA3.exe)
workspace_dir: absolute path to your ORYZA workspace (e.g., /path/to/oryza_workspace)
control_file: name of the control file inside the workspace (e.g., control.dat)
daily_output_file: name of the daily output file produced by ORYZA (e.g., res.dat)
crop_template_file and crop_target_file: crop file names inside the workspace(optional) treatment_to_exp: mapping from N0–N3 to your experiment files

--F. Output parsing (may require small adaptation)
The wrapper parses the daily output file (e.g., res.dat) to extract LAI and WAGT on the observation dates.
Your daily output file contains a date column (or a convertible time index) and columns for the target variables.
If your output format differs, adjust the parser in oryza_calib/runner.py (_parse_res_dat) to match your column names/layout.```

## Reproducibility details

The scripts expose the key SCE-UA hyperparameters:
- `iterations` (e.g., 200000)
- `ngs` (number of complexes; e.g., 40)
- `kstop` (convergence stopping rule; e.g., 200)

These correspond to the SCE-UA workflow described in the manuscript (initialization → ranking → complexes/shuffling → evolution → convergence).

## License

MIT (see `LICENSE`).
