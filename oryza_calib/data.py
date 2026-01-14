from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple
import pandas as pd
import re

REQUIRED_COLUMNS = {"date", "variety", "treatment", "phase", "variable", "value"}

def load_observations_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Observation CSV missing columns: {sorted(missing)}. "
                         f"Required: {sorted(REQUIRED_COLUMNS)}")
    df["date"] = pd.to_datetime(df["date"])
    return df

def subset_obs(df: pd.DataFrame, *, variety: str, target: str,
               treatments: Optional[Sequence[str]] = None,
               phases: Optional[Sequence[str]] = None) -> pd.DataFrame:
    out = df[(df["variety"] == variety) & (df["variable"] == target)].copy()
    if treatments is not None:
        out = out[out["treatment"].isin(list(treatments))].copy()
    if phases is not None:
        out = out[out["phase"].isin(list(phases))].copy()
    out = out.sort_values("date")
    return out

def pivot_series(df: pd.DataFrame) -> pd.Series:
    # If multiple records per date exist, average them (e.g., replicates)
    ser = df.groupby("date")["value"].mean().sort_index()
    ser.name = "obs"
    return ser

def list_levels(df: pd.DataFrame, col: str) -> List[str]:
    return sorted(df[col].dropna().unique().tolist())


def load_crop_sample_xlsx(
    path: str,
    *,
    default_variety: str = "v1",
    variety_map: Optional[Dict[str, str]] = None,
    phase_labels: Sequence[str] = ("TS", "SA", "AM"),
    phase_assignment: str = "equal_chunks",
) -> pd.DataFrame:
    """
    Load `crop_sample_data.xlsx` into the tidy observation format used by this repo.

    Expected sheet-name pattern (case-insensitive):
        avg_n0v1, avg_n1v1, avg_n2v1, avg_n3v1, ... (and optionally v2, v3, ...)

    Expected columns inside each sheet:
        Date, LAI, WAGT (and optionally a DOY column)

    Notes
    -----
    - The Excel does not contain explicit phenology-phase labels (TS/SA/AM). For the public example,
      phases are assigned from the ordered sampling dates (default: equal-sized chunks).
      If you have exact phase boundaries from field records, convert your observations into the tidy CSV
      format and provide the phase column explicitly.

    - Sheet variety IDs such as 'v1' can be mapped to cultivar names via `variety_map`, e.g.:
        variety_map={"v1": "yixiangyou2115"}
    """
    import re
    import pandas as pd

    xls = pd.ExcelFile(path)
    frames = []

    # Match: avg_n{N}v{V}, e.g., avg_n0v1
    rx = re.compile(r"^avg[_\-]?n(?P<n>\d+)v(?P<v>\d+)$", re.IGNORECASE)

    for sheet in xls.sheet_names:
        m = rx.match(sheet.strip())
        if not m:
            continue

        n = int(m.group("n"))
        v = m.group("v")
        sheet_variety_id = f"v{v}" if v else default_variety

        # Apply optional mapping from v1/v2/... to a cultivar name
        if variety_map and sheet_variety_id in variety_map:
            variety = variety_map[sheet_variety_id]
        else:
            variety = sheet_variety_id

        treatment = f"N{n}"

        df = pd.read_excel(path, sheet_name=sheet)
        if "Date" not in df.columns:
            raise ValueError(f"Sheet '{sheet}' is missing a 'Date' column.")
        df = df.copy()
        df["date"] = pd.to_datetime(df["Date"])

        # Keep only known variables if present
        value_cols = [c for c in ["LAI", "WAGT"] if c in df.columns]
        if not value_cols:
            raise ValueError(f"Sheet '{sheet}' has no LAI/WAGT columns.")

        df = df[["date"] + value_cols].sort_values("date")

        # Assign phases
        if phase_assignment == "equal_chunks":
            nrows = len(df)
            k = len(phase_labels)
            base_size = nrows // k
            rem = nrows % k
            sizes = [base_size + (1 if i < rem else 0) for i in range(k)]

            phase = []
            for lab, sz in zip(phase_labels, sizes):
                phase.extend([lab] * sz)
            df["phase"] = phase

        else:
            raise ValueError(f"Unsupported phase_assignment: {phase_assignment}")

        # Melt into tidy
        tidy = df.melt(
            id_vars=["date", "phase"],
            value_vars=value_cols,
            var_name="variable",
            value_name="value",
        )
        tidy["variety"] = variety
        tidy["treatment"] = treatment
        frames.append(tidy[["date", "variety", "treatment", "phase", "variable", "value"]])

    if not frames:
        raise ValueError("No sheets matched the expected pattern 'avg_n{0-9}v{0-9}'.")

    out = pd.concat(frames, ignore_index=True)
    return out


