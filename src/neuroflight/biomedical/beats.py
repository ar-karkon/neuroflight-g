"""Beat-to-beat feature extraction from ECG, continuous ABP and TCD waveforms.

Each beat is the interval between consecutive ECG R peaks. Within that
interval: SBP = max ABP, DBP = min ABP, MAP = mean ABP, and mean/systolic/
diastolic BFV likewise. Cycle means are unaffected by the pulse-transit
delay between ECG and finger pressure; SBP/DBP belong to the pressure pulse
whose upstroke falls in the interval.

Beats are flagged (not silently dropped) when they fail plausibility rules,
so downstream code and reports can count them.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

RR_RANGE_S = (0.4, 1.7)  # 35-150 bpm
RR_MAX_JUMP = 0.30  # relative change vs. local median (ectopy / missed beat)
MAP_RANGE_MMHG = (30.0, 200.0)
MIN_PULSE_PRESSURE_MMHG = 10.0  # Finapres physiocal / flat segments
BFV_RANGE_CM_S = (5.0, 200.0)

MAX_GRID_GAP_S = 3.0  # no interpolation across longer gaps between valid beats

ETCO2_MIN_BREATH_S = 2.0
ETCO2_MIN_PROMINENCE_MMHG = 5.0


def detect_r_peaks(ecg: np.ndarray, fs: float) -> np.ndarray:
    """R-peak sample indices (in ``fs``) via WFDB XQRS on a 250 Hz copy."""
    from scipy.signal import resample_poly
    from wfdb import processing

    factor = max(1, int(round(fs / 250.0)))
    x = resample_poly(ecg, 1, factor) if factor > 1 else np.asarray(ecg)
    q = processing.xqrs_detect(x, fs / factor, verbose=False)
    if len(q) == 0:
        return np.array([], dtype=int)
    # refine to the local maximum of |ecg| in the full-rate signal (±20 ms)
    q = np.asarray(q) * factor
    half = int(0.02 * fs)
    out = []
    a = np.abs(ecg - np.median(ecg))
    for i in q:
        lo, hi = max(0, i - half), min(len(ecg), i + half + 1)
        out.append(lo + int(np.argmax(a[lo:hi])))
    return np.unique(np.asarray(out, dtype=int))


def end_tidal(co2: np.ndarray, fs: float) -> tuple[np.ndarray, np.ndarray]:
    """Breath-by-breath end-tidal CO2: (times_s, values_mmHg) at waveform peaks."""
    from scipy.signal import find_peaks

    pk, _ = find_peaks(
        co2, distance=int(ETCO2_MIN_BREATH_S * fs), prominence=ETCO2_MIN_PROMINENCE_MMHG
    )
    return pk / fs, co2[pk]


def beat_table(
    fs: float,
    ecg: np.ndarray,
    abp: np.ndarray,
    bfv_r: np.ndarray | None = None,
    bfv_l: np.ndarray | None = None,
    co2: np.ndarray | None = None,
    t0: float = 0.0,
) -> pd.DataFrame:
    """One row per R-R interval, times in seconds relative to ``t0``.

    Columns: t_s (beat start), rr_s, hr_bpm, sbp/dbp/map_mmhg, pp_mmhg,
    bfv_{r,l}_mean/sys/dia_cm_s, etco2_mmhg (interpolated from breaths),
    valid_hemo (bool), valid_bfv_r, valid_bfv_l, reason.
    """
    r = detect_r_peaks(ecg, fs)
    if len(r) < 3:
        return pd.DataFrame()
    starts, ends = r[:-1], r[1:]
    rr = (ends - starts) / fs
    n = len(rr)

    def per_beat(x):
        if x is None:
            return (np.full(n, np.nan),) * 3
        mean, mx, mn = np.empty(n), np.empty(n), np.empty(n)
        for i, (a, b) in enumerate(zip(starts, ends)):
            seg = x[a:b]
            mean[i], mx[i], mn[i] = seg.mean(), seg.max(), seg.min()
        return mean, mx, mn

    map_, sbp, dbp = per_beat(abp)
    br_m, br_s, br_d = per_beat(bfv_r)
    bl_m, bl_s, bl_d = per_beat(bfv_l)
    t = starts / fs + t0

    df = pd.DataFrame({
        "t_s": t, "rr_s": rr, "hr_bpm": 60.0 / rr,
        "sbp_mmhg": sbp, "dbp_mmhg": dbp, "map_mmhg": map_, "pp_mmhg": sbp - dbp,
        "bfv_r_mean_cm_s": br_m, "bfv_r_sys_cm_s": br_s, "bfv_r_dia_cm_s": br_d,
        "bfv_l_mean_cm_s": bl_m, "bfv_l_sys_cm_s": bl_s, "bfv_l_dia_cm_s": bl_d,
    })

    if co2 is not None:
        bt, et = end_tidal(co2, fs)
        df["etco2_mmhg"] = np.interp(t, bt + t0, et) if len(bt) >= 2 else np.nan
    else:
        df["etco2_mmhg"] = np.nan

    # --- plausibility flags
    reasons = [[] for _ in range(n)]
    local = pd.Series(rr).rolling(9, center=True, min_periods=3).median().to_numpy()
    for i in range(n):
        if not RR_RANGE_S[0] <= rr[i] <= RR_RANGE_S[1]:
            reasons[i].append("rr_range")
        elif abs(rr[i] - local[i]) > RR_MAX_JUMP * local[i]:
            reasons[i].append("rr_jump")
        if not MAP_RANGE_MMHG[0] <= map_[i] <= MAP_RANGE_MMHG[1]:
            reasons[i].append("map_range")
        if sbp[i] - dbp[i] < MIN_PULSE_PRESSURE_MMHG:
            reasons[i].append("low_pulse_pressure")
    df["valid_hemo"] = [not r_ for r_ in reasons]
    for side, m in (("r", br_m), ("l", bl_m)):
        ok = (m >= BFV_RANGE_CM_S[0]) & (m <= BFV_RANGE_CM_S[1]) & df["valid_hemo"].to_numpy()
        df[f"valid_bfv_{side}"] = ok
    df["reason"] = [",".join(r_) for r_ in reasons]
    return df


def to_grid(beats: pd.DataFrame, t_start: float, t_end: float, rate_hz: float = 1.0,
            columns: tuple[str, ...] | None = None) -> pd.DataFrame:
    """Resample valid beats onto a uniform grid by linear interpolation
    between beat centres. Grid points farther than ``MAX_GRID_GAP_S`` from
    any valid beat are NaN rather than interpolated across gaps."""
    cols = columns or ("hr_bpm", "sbp_mmhg", "dbp_mmhg", "map_mmhg",
                       "bfv_r_mean_cm_s", "bfv_l_mean_cm_s", "etco2_mmhg")
    grid = np.arange(t_start, t_end + 1e-9, 1.0 / rate_hz)
    out = {"t_s": grid}
    centre = beats["t_s"].to_numpy() + beats["rr_s"].to_numpy() / 2
    for c in cols:
        valid = beats["valid_hemo"].to_numpy()
        if c.startswith("bfv_r"):
            valid = beats["valid_bfv_r"].to_numpy()
        elif c.startswith("bfv_l"):
            valid = beats["valid_bfv_l"].to_numpy()
        x, y = centre[valid], beats[c].to_numpy()[valid]
        ok = np.isfinite(y)
        x, y = x[ok], y[ok]
        if len(x) < 2:
            out[c] = np.full(len(grid), np.nan)
            continue
        g = np.interp(grid, x, y, left=np.nan, right=np.nan)
        idx = np.clip(np.searchsorted(x, grid), 1, len(x) - 1)
        nearest = np.minimum(np.abs(grid - x[idx - 1]), np.abs(grid - x[idx]))
        g[nearest > MAX_GRID_GAP_S] = np.nan
        out[c] = g
    return pd.DataFrame(out)
