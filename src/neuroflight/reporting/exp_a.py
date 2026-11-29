"""Markdown report and figures for experiment A, generated from saved outputs."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

LABELS = {"hr_bpm": "Heart rate", "map_mmhg": "Finger MAP", "bfv_mean_cm_s": "MCA BFV"}
MODEL_ORDER = ["zero", "mean_curve", "static_gain", "first_order", "physical", "hybrid"]
COHORTS = ["Control (LOSO)", "DM (OOD)", "DMOH (OOD)"]


def write_report(out_dir: str | Path, targets) -> Path:
    out = Path(out_dir)
    s = pd.read_csv(out / "summary.csv")
    meta = json.loads((out / "metrics.json").read_text())
    lines = [
        f"# Experiment A results — `{meta['experiment']}`",
        "",
        "Protocol: `docs/validation.md` (registered before fitting). "
        f"Commit `{(meta['git_commit'] or 'unknown')[:10]}`, generated {meta['generated_utc']}.",
        "",
        "Primary metric: per-subject RMSE of % change over 0–240 s, mean of HR, MAP and BFV; "
        "median (IQR) over subjects. Coverage: fraction of samples inside the nominal 90 % "
        "interval. Lower RMSE is better.",
        "",
    ]
    for cohort in COHORTS:
        c = s[s.cohort == cohort].set_index("model").reindex(MODEL_ORDER)
        if c.empty or c.n.isna().all():
            continue
        lines += [f"## {cohort} (n = {int(c.n.dropna().iloc[0])})", "",
                  "| Model | RMSE median (IQR) | Early 0–30 s | "
                  + " | ".join(LABELS[v] for v in targets) + " | Coverage | Width |",
                  "| --- | --- | --- | " + " | ".join("---" for _ in targets) + " | --- | --- |"]
        for m, r in c.iterrows():
            lines.append(
                f"| {m} | {r.rmse_median:.2f} ({r.rmse_q1:.2f}–{r.rmse_q3:.2f}) | "
                f"{r.early_median:.2f} | "
                + " | ".join(f"{r[f'rmse_{v}']:.2f}" for v in targets)
                + f" | {r.coverage:.2f} | {r.width:.1f} |"
            )
        lines.append("")

    lines += ["## Paired comparisons (difference in primary metric, model − reference)", "",
              "Negative = model better. Bold = 95 % bootstrap CI excludes 0.", "",
              "| Cohort | Model | Reference | Mean diff | 95 % CI | n |",
              "| --- | --- | --- | --- | --- | --- |"]
    for c in meta["comparisons"]:
        cohort = "Control (LOSO)" if c["split"] == "loso" else f"{c['groups']} (OOD)"
        d = f"{c['mean_diff']:+.2f}"
        ci = f"{c['ci_low']:+.2f} to {c['ci_high']:+.2f}"
        if c["excludes_zero"]:
            d, ci = f"**{d}**", f"**{ci}**"
        lines.append(f"| {cohort} | {c['model']} | {c['reference']} | {d} | {ci} | {c['n']} |")

    p = meta["physical_params_all_controls"]
    lines += ["", "## Physical model parameters (fitted on all 16 controls)", "",
              "| Parameter | Value |", "| --- | --- |"]
    lines += [f"| `{k}` | {v:.3f} |" for k, v in p.items()]
    lines += ["", f"Hybrid ridge α (all controls): {meta['hybrid_alphas_all_controls']}", "",
              "Environment: Python " + meta["python"] + f", NumPy {meta['numpy']}, "
              f"SciPy {meta['scipy']}, pandas {meta['pandas']}.", ""]
    path = out / "report.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def plot_predictions(out_dir: str | Path, data, targets, path: str | Path) -> Path:
    """Observed median curve vs median model predictions per cohort."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out = Path(out_dir)
    z = np.load(out / "predictions.npz")
    by_group = {"Control": ("loso", "Control (LOSO)"), "DM": ("ood", "DM (OOD)"),
                "DMOH": ("ood", "DMOH (OOD)")}
    show = ["mean_curve", "static_gain", "physical", "hybrid"]
    colors = {"mean_curve": "#7f7f7f", "static_gain": "#bcbd22", "physical": "#1f6fb4",
              "hybrid": "#c8553d"}
    fig, axes = plt.subplots(len(targets), 3, figsize=(11, 8), sharex=True, sharey="row")
    for col, (grp, (split, title)) in enumerate(by_group.items()):
        subs = [s for s in data if s.group == grp]
        if not subs:
            continue
        t = subs[0].t
        y = np.stack([s.y for s in subs])
        for row, v in enumerate(targets):
            ax = axes[row, col]
            med = np.nanmedian(y[:, row], 0)
            q1, q3 = np.nanpercentile(y[:, row], [25, 75], 0)
            ax.fill_between(t, q1, q3, color="k", alpha=0.10, lw=0)
            ax.plot(t, med, color="k", lw=1.2, label="observed (median, IQR)")
            for m in show:
                P = np.stack([z[f"{split}/{m}/{s.subject}/pred"][row] for s in subs])
                ax.plot(t, np.median(P, 0), color=colors[m], lw=1.1, label=m)
            ax.axhline(0, color="0.7", lw=0.6)
            if col == 0:
                ax.set_ylabel(f"{LABELS[v]}\n% change")
            if row == 0:
                ax.set_title(f"{title}, n={len(subs)}", fontsize=9)
    for ax in axes[-1]:
        ax.set_xlabel("Time from tilt onset [s]")
    axes[0, 0].legend(fontsize=7, frameon=False)
    fig.suptitle("Experiment A: observed vs predicted tilt response (held-out subjects)",
                 fontsize=10)
    fig.tight_layout()
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(p, dpi=150)
    plt.close(fig)
    return p
