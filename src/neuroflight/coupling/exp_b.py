"""Experiment B: engineering validation of the flight-physiology coupling."""

from __future__ import annotations

import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from neuroflight.coupling import flight_physiology as fp
from neuroflight.evaluation_utils import git_commit
from neuroflight.flight.replay import load_run
from neuroflight.flight.runner import run_scenario
from neuroflight.flight.scenarios import load_catalog

STEADY_TOL_PCT = 0.05


def run(model_path=fp.DEFAULT_MODEL, seed: int = 1, work_dir: str | None = None) -> dict:
    work = Path(work_dir or tempfile.mkdtemp(prefix="exp_b_"))
    params, art, model_sha = fp.load_model(model_path)
    rows, coupled = [], {}
    for sid in load_catalog():
        res = [run_scenario(sid, work, seed=seed, run_id=f"{sid}-rep{k}") for k in (1, 2)]
        outs = [fp.couple_run(r.run_dir, model_path) for r in res]
        df = pd.read_csv(outs[0][0] / "coupled.csv")
        tel = res[0].telemetry
        steady = None
        if sid == "level_cruise":
            steady = bool((df[["hr_pct", "map_pct", "bfv_pct"]].abs() < STEADY_TOL_PCT).all().all())
        checks = {
            "telemetry_reproducible": res[0].metadata.telemetry_sha256 == res[1].metadata.telemetry_sha256,
            "coupled_reproducible": outs[0][1]["coupled_sha256"] == outs[1][1]["coupled_sha256"],
            # compare against telemetry as stored on disk (what downstream consumers read)
            "synchronised": bool(np.array_equal(df.t_s.to_numpy(), load_run(res[0].run_dir)[1].t_s.to_numpy())),
            "finite": bool(np.isfinite(df[["hr_pct", "map_pct", "bfv_pct"]].to_numpy()).all()),
            "labelled": bool(df.in_domain.notna().all()),
        }
        if steady is not None:
            checks["steady_state_sanity"] = steady
        rows.append({"scenario": sid, **checks, "passed": all(checks.values()),
                     "in_domain_fraction": outs[0][1]["in_domain_fraction"],
                     "in_domain_strict_fraction": outs[0][1]["in_domain_strict_fraction"],
                     "out_of_domain_reasons": outs[0][1]["out_of_domain_reasons"],
                     "ranges": outs[0][1]["ranges"]})
        coupled[sid] = df
    return {"rows": rows, "coupled": coupled, "model_sha256": model_sha, "model": art["model"],
            "seed": seed}


def write(result: dict, out_dir: str | Path, figure: str | Path | None = None) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    meta = {"experiment": "exp_b_coupling_v1",
            "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "git_commit": git_commit(), "model": result["model"],
            "model_sha256": result["model_sha256"], "seed": result["seed"],
            "all_passed": all(r["passed"] for r in result["rows"]), "scenarios": result["rows"]}
    (out / "metrics.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    lines = ["# Experiment B — flight–physiology coupling (`exp_b_coupling_v1`)", "",
             f"Commit `{(meta['git_commit'] or 'unknown')[:10]}`; model `{meta['model']}` "
             f"(sha256 `{meta['model_sha256'][:12]}`). **All criteria passed: "
             f"{'yes' if meta['all_passed'] else 'NO'}.**", "",
             "| Scenario | Reproducible (telemetry / coupled) | Synchronised | Finite | Steady-state | "
             "In-domain (input / strict) | gz range [g] | HR % | MAP % | BFV % |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    yn = lambda b: "—" if b is None else ("yes" if b else "**no**")  # noqa: E731
    for r in result["rows"]:
        rg = r["ranges"]
        lines.append(
            f"| {r['scenario']} | {yn(r['telemetry_reproducible'])} / {yn(r['coupled_reproducible'])} | "
            f"{yn(r['synchronised'])} | {yn(r['finite'])} | {yn(r.get('steady_state_sanity'))} | "
            f"{r['in_domain_fraction']:.1%} / {r['in_domain_strict_fraction']:.1%} | {rg['gz_pilot_g'][0]:.3f}–{rg['gz_pilot_g'][1]:.3f} | "
            f"{rg['hr_pct'][0]:+.2f} to {rg['hr_pct'][1]:+.2f} | "
            f"{rg['map_pct'][0]:+.2f} to {rg['map_pct'][1]:+.2f} | "
            f"{rg['bfv_pct'][0]:+.2f} to {rg['bfv_pct'][1]:+.2f} |")
    lines += ["", "Strict: input in domain *and* no out-of-domain input within the model's "
              "memory (3 x slowest time constant). Out-of-domain samples are model extrapolations (input rate or level beyond the "
              "tilt calibration) and carry no physiological validity. Output magnitudes are "
              "small because civil scenarios stay near 1 g.", ""]
    paths = [out / "metrics.json", out / "report.md"]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
    if figure:
        paths.append(plot(result, figure))
    return paths


def plot(result: dict, path: str | Path) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    show = ["elevator_doublet", "light_turbulence_cruise"]
    fig, axes = plt.subplots(4, len(show), figsize=(10, 8), sharex="col")
    for c, sid in enumerate(show):
        df = result["coupled"][sid]
        out = ~df.in_domain_strict.to_numpy()
        for r, (col, lab) in enumerate([("gz_pilot_g", "Gz at pilot [g]"), ("hr_pct", "HR %"),
                                        ("map_pct", "MAP %"), ("bfv_pct", "MCA BFV %")]):
            ax = axes[r, c]
            ax.plot(df.t_s, df[col], color="#1f6fb4", lw=0.9)
            y = df[col].to_numpy()
            ax.plot(df.t_s[out], y[out], ".", color="#c8553d", ms=1.5,
                    label="outside strict validity domain" if r == 0 else None)
            if c == 0:
                ax.set_ylabel(lab)
            if r == 0:
                ax.set_title(sid, fontsize=9)
                ax.legend(fontsize=7, frameon=False)
        axes[-1, c].set_xlabel("Time [s]")
    fig.suptitle("Experiment B: civil flight telemetry driving the tilt-calibrated model "
                 "(exploratory, not physiological prediction)", fontsize=9)
    fig.tight_layout()
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(p, dpi=150)
    plt.close(fig)
    return p
