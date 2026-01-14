from __future__ import annotations
import numpy as np

def rmse(sim: np.ndarray, obs: np.ndarray) -> float:
    sim = np.asarray(sim, dtype=float)
    obs = np.asarray(obs, dtype=float)
    if sim.shape != obs.shape:
        raise ValueError(f"Shape mismatch: sim{sim.shape} vs obs{obs.shape}")
    return float(np.sqrt(np.mean((sim - obs) ** 2)))

def mae(sim: np.ndarray, obs: np.ndarray) -> float:
    sim = np.asarray(sim, dtype=float)
    obs = np.asarray(obs, dtype=float)
    if sim.shape != obs.shape:
        raise ValueError(f"Shape mismatch: sim{sim.shape} vs obs{obs.shape}")
    return float(np.mean(np.abs(sim - obs)))

def r2(sim: np.ndarray, obs: np.ndarray) -> float:
    sim = np.asarray(sim, dtype=float)
    obs = np.asarray(obs, dtype=float)
    ss_res = np.sum((obs - sim) ** 2)
    ss_tot = np.sum((obs - np.mean(obs)) ** 2)
    return float(1.0 - ss_res / ss_tot) if ss_tot != 0 else float("nan")
