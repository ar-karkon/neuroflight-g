"""Beat-to-beat tilt-response features for the primary analysis set.

For every subject in the QC primary set this writes, under
``data/processed/vasoreg_tilt/`` (not committed; derived from raw data):

* ``<sid>_beats.csv`` — one row per beat in [-120, +300] s around tilt onset
* ``<sid>_grid1hz.csv`` — valid beats on a uniform 1 Hz grid, plus the
  hydrostatic input ``gz_body_g`` (head-to-foot gravity component)

and an aggregated, committable summary under ``results/features/``.

Hydrostatic input: the table moves from supine (0 deg) to 80 deg. The table
transit time is not recorded, so the input is modelled as a step at the
marker: gz_body_g = sin(80 deg) = 0.985 from onset until the recorded tilt
end marker, 0 otherwise. Each grid row carries ``tilted`` (bool); samples
after the tilt end (return to supine) are excluded from tilt-response
summaries and the time-course figure. Finger ABP is
reported as recorded; whether Finapres height correction was active during
tilt is not documented.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from neuroflight.biomedical import beats, qc_vasoreg
from neuroflight.biomedical.datasets import vasoreg as ds

WINDOW_S = qc_vasoreg.WINDOW_S
TILT_ANGLE_DEG = 80.0
BASELINE_S = (-60.0, 0.0)
RESPONSE_WINDOWS_S = {"early_0_30": (0.0, 30.0), "w30_60": (30.0, 60.0),
                      "w120_180": (120.0, 180.0), "late_240_300": (240.0, 300.0)}
VARIABLES = ("hr_bpm", "map_mmhg", "sbp_mmhg", "bfv_mean_cm_s", "etco2_mmhg")
MIN_VALID_BEAT_FRAC = 0.8
DEFAULT_OUT = Path("data/processed/vasoreg_tilt")


def tilted_mask(t_rel: np.ndarray, tilt_end_rel: float) -> np.ndarray:
    """True while the table is at 80 deg: onset (t=0) up to the end marker."""
    return (t_rel >= 0.0) & (t_rel < tilt_end_rel)


def gz_body(t_rel: np.ndarray, tilt_end_rel: float = math.inf) -> np.ndarray:
    return np.where(tilted_mask(t_rel, tilt_end_rel), math.sin(math.radians(TILT_ANGLE_DEG)), 0.0)


def extract_subject(sid: str, onset_s: float, end_s: float, usable_r: bool, usable_l: bool,
                    root=ds.DEFAULT_DIR) -> tuple[pd.DataFrame, pd.DataFrame]:
    rec = ds.load_tilt_record(sid, root)
    fs = rec["fs"]
    a = max(0, int((onset_s + WINDOW_S[0]) * fs))
    b = min(len(rec["t_s"]), int((onset_s + WINDOW_S[1]) * fs))
    sl = slice(a, b)
    bt = beats.beat_table(
        fs, rec["ecg_mv"][sl], rec["abp_mmhg"][sl],
        rec["bfv_r_cm_s"][sl] if usable_r else None,
        rec["bfv_l_cm_s"][sl] if usable_l else None,
        rec["co2_mmhg"][sl], t0=a / fs - onset_s,
    )
    if not usable_r:
        bt["valid_bfv_r"] = False
    if not usable_l:
        bt["valid_bfv_l"] = False
    grid = beats.to_grid(bt, WINDOW_S[0], WINDOW_S[1], 1.0)
    # bilateral mean where both sides are usable, else the usable side
    grid["bfv_mean_cm_s"] = grid[["bfv_r_mean_cm_s", "bfv_l_mean_cm_s"]].mean(axis=1, skipna=True)
    t_rel = grid["t_s"].to_numpy()
    grid["tilted"] = tilted_mask(t_rel, end_s - onset_s)
    grid["gz_body_g"] = gz_body(t_rel, end_s - onset_s)
    return bt, grid


def response_summary(sid: str, group: str, grid: pd.DataFrame, beats_df: pd.DataFrame) -> dict:
    row: dict = {"subject": sid, "group": group,
                 "n_beats": int(len(beats_df)),
                 "valid_beat_frac": float(beats_df["valid_hemo"].mean()) if len(beats_df) else 0.0}
    base = grid[(grid.t_s >= BASELINE_S[0]) & (grid.t_s < BASELINE_S[1])]
    tilt = grid[grid.tilted]  # never average return-to-supine samples into a tilt window
    row["tilt_end_rel_s"] = float(tilt.t_s.max() + 1.0) if len(tilt) else np.nan
    for v in VARIABLES:
        b = float(base[v].mean())
        row[f"{v}_baseline"] = b
        for name, (lo, hi) in RESPONSE_WINDOWS_S.items():
            w = tilt[(tilt.t_s >= lo) & (tilt.t_s < hi)][v]
            m = float(w.mean())
            row[f"{v}_{name}"] = m
            row[f"{v}_{name}_pct"] = 100.0 * (m - b) / b if b and np.isfinite(b) else np.nan
    return row


def run(qc_json: str | Path = "results/qc/vasoreg_tilt_qc.json", out_dir=DEFAULT_OUT,
        root=ds.DEFAULT_DIR) -> pd.DataFrame:
    qc = json.loads(Path(qc_json).read_text())
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for s in qc["subjects"]:
        if not s["usable_for_primary"]:
            continue
        sid = s["subject"]
        ch = s["channels"]
        bt, grid = extract_subject(sid, s["tilt"]["onset_s"], s["tilt"]["end_s"],
                                   ch["bfv_r_cm_s"]["usable"], ch["bfv_l_cm_s"]["usable"], root)
        bt.to_csv(out / f"{sid}_beats.csv", index=False, float_format="%.5g")
        grid.to_csv(out / f"{sid}_grid1hz.csv", index=False, float_format="%.5g")
        r = response_summary(sid, s["group"], grid, bt)
        r["included"] = r["valid_beat_frac"] >= MIN_VALID_BEAT_FRAC
        rows.append(r)
    return pd.DataFrame(rows)


def group_table(summary: pd.DataFrame) -> pd.DataFrame:
    inc = summary[summary.included]
    recs = []
    for group, g in [("All", inc)] + list(inc.groupby("group")):
        for v in VARIABLES:
            rec = {"group": group, "variable": v, "n": int(g[f"{v}_baseline"].notna().sum()),
                   "baseline_median": g[f"{v}_baseline"].median()}
            for name in RESPONSE_WINDOWS_S:
                col = g[f"{v}_{name}_pct"]
                rec[f"{name}_pct_median"] = col.median()
                rec[f"{name}_pct_iqr"] = f"{col.quantile(.25):.1f} to {col.quantile(.75):.1f}"
            recs.append(rec)
    return pd.DataFrame(recs)


def write_results(summary: pd.DataFrame, out_dir="results/features") -> tuple[Path, Path, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    s_path = out / "vasoreg_tilt_subject_summary.csv"
    g_path = out / "vasoreg_tilt_group_summary.csv"
    m_path = out / "vasoreg_tilt_response.md"
    summary.to_csv(s_path, index=False, float_format="%.4g")
    gt = group_table(summary)
    gt.to_csv(g_path, index=False, float_format="%.4g")

    excluded = summary[~summary.included]
    lines = [
        "# Tilt response (80° head-up tilt), beat-to-beat features",
        "",
        f"Subjects processed: {len(summary)}; included (≥{MIN_VALID_BEAT_FRAC:.0%} valid beats): "
        f"{int(summary.included.sum())}"
        + (f"; excluded: {', '.join(excluded.subject)}" if len(excluded) else "") + ".",
        f"Baseline: mean over [{BASELINE_S[0]:.0f}, {BASELINE_S[1]:.0f}) s before tilt onset. "
        "Values: median % change from baseline (IQR) across subjects. Response windows "
        "use only samples recorded while tilted (onset to the tilt-end marker); for "
        f"{int((summary.tilt_end_rel_s < RESPONSE_WINDOWS_S['late_240_300'][1]).sum())} "
        "subjects the tilt ended before +300 s, so their 240–300 s window is shorter.",
        "",
        "Descriptive only — no hypothesis test, no model. BFV absolute values depend on the "
        f"{ds.MCA_CM_S_PER_V} cm/s/V calibration; % changes do not.",
        "",
        "| Group | Variable | n | Baseline (median) | 0–30 s | 30–60 s | 120–180 s | 240–300 s |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for _, r in gt.iterrows():
        cells = [f"{r[f'{k}_pct_median']:+.1f} ({r[f'{k}_pct_iqr']})" for k in RESPONSE_WINDOWS_S]
        lines.append(f"| {r.group} | {r.variable} | {r.n} | {r.baseline_median:.1f} | " + " | ".join(cells) + " |")
    lines += ["", "---", "", qc_vasoreg.ATTRIBUTION, ""]
    m_path.write_text("\n".join(lines), encoding="utf-8")
    return s_path, g_path, m_path


def plot_time_course(out_dir_processed=DEFAULT_OUT, summary: pd.DataFrame | None = None,
                     path="paper/figures/vasoreg_tilt_time_course.png") -> Path:
    """Group median (IQR band) of % change from baseline, 1 Hz grid."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    proc = Path(out_dir_processed)
    inc = set(summary[summary.included].subject) if summary is not None else None
    groups = dict(zip(summary.subject, summary.group)) if summary is not None else {}
    series: dict[str, dict[str, list[np.ndarray]]] = {}
    t = None
    for f in sorted(proc.glob("*_grid1hz.csv")):
        sid = f.name.split("_")[0]
        if inc is not None and sid not in inc:
            continue
        g = pd.read_csv(f)
        t = g.t_s.to_numpy()
        base = g[(g.t_s >= BASELINE_S[0]) & (g.t_s < BASELINE_S[1])]
        post = (g.t_s >= 0) & ~g.tilted  # returned to supine: not part of the tilt response
        grp = "Control" if groups.get(sid) == "Control" else "DM/DMOH"
        for v in ("hr_bpm", "map_mmhg", "bfv_mean_cm_s", "etco2_mmhg"):
            pct = 100 * (g[v].to_numpy() - base[v].mean()) / base[v].mean()
            pct[post.to_numpy()] = np.nan
            series.setdefault(v, {}).setdefault(grp, []).append(pct)
    labels = {"hr_bpm": "Heart rate", "map_mmhg": "Finger MAP",
              "bfv_mean_cm_s": "MCA BFV (mean)", "etco2_mmhg": "End-tidal CO$_2$"}
    fig, axes = plt.subplots(4, 1, figsize=(7, 9), sharex=True)
    colors = {"Control": "#1f6fb4", "DM/DMOH": "#c8553d"}
    for ax, v in zip(axes, labels):
        for grp, arrs in sorted(series.get(v, {}).items()):
            a = np.vstack(arrs)
            med = np.nanmedian(a, 0)
            q1, q3 = np.nanpercentile(a, [25, 75], 0)
            ax.plot(t, med, color=colors[grp], label=f"{grp} (n={len(arrs)})")
            ax.fill_between(t, q1, q3, color=colors[grp], alpha=0.18, lw=0)
        ax.axvline(0, color="0.3", lw=0.8, ls="--")
        ax.axhline(0, color="0.6", lw=0.6)
        ax.set_ylabel(f"{labels[v]}\n% change")
    axes[0].legend(frameon=False, fontsize=8)
    axes[-1].set_xlabel("Time from tilt onset [s]")
    fig.suptitle("80° head-up tilt: median and IQR across subjects", fontsize=10)
    fig.tight_layout()
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(p, dpi=150)
    plt.close(fig)
    return p
