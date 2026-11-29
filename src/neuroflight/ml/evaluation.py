"""Experiment A runner: leave-one-subject-out on controls, out-of-domain test
on DM/DMOH, prediction intervals, metrics and paired bootstrap comparisons.

Protocol: docs/validation.md (registered before any model was fitted).
"""

from __future__ import annotations

import json
import math
import platform
import subprocess
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from neuroflight import __version__
from neuroflight.biomedical import hemodynamics as hm
from neuroflight.ml import models as M
from neuroflight.ml.dataset import SubjectCurves, TaskConfig, load_dataset

COMPARISONS = (
    ("hybrid", "physical"),
    ("physical", "mean_curve"),
    ("hybrid", "mean_curve"),
    ("first_order", "static_gain"),
    ("physical", "static_gain"),
    ("mean_curve", "zero"),
)


# ---------------------------------------------------------------- fitting
def _fit_job(args):
    t, y, g, seed, x0 = args
    p, _ = hm.fit(t, y, g, starts=2 if x0 is not None else 8, seed=seed,
                  x0=hm.Params.from_array(x0) if x0 is not None else None)
    return p.to_array()


def prefill_physical(cache: M.PhysicalCache, sets: list[list[SubjectCurves]], workers: int,
                     log=print) -> None:
    """Fit the physical model for every training set in parallel."""
    todo = {}
    for train in sets:
        key = frozenset(s.subject for s in train)
        if key not in cache.fits and key not in todo:
            todo[key] = train
    x0 = None  # data-independent initialisation (see run())
    jobs = [(tr[0].t, np.stack([s.y for s in tr]), float(np.mean([np.nanmax(s.gz) for s in tr])),
             cache.seed, x0) for tr in todo.values()]
    log(f"fitting physical model for {len(jobs)} training sets on {workers} workers")
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for i, (key, arr) in enumerate(zip(todo, ex.map(_fit_job, jobs, chunksize=1)), 1):
            cache.fits[key] = hm.Params.from_array(arr)
            if i % 25 == 0 or i == len(jobs):
                log(f"  {i}/{len(jobs)}")


# ---------------------------------------------------------------- metrics
def rmse(pred: np.ndarray, y: np.ndarray, t: np.ndarray, window) -> np.ndarray:
    """Per-target RMSE over window [lo, hi)."""
    w = (t >= window[0]) & (t < window[1])
    return np.sqrt(np.nanmean((pred[:, w] - y[:, w]) ** 2, axis=1))


def conformal_q(abs_res: np.ndarray, coverage: float) -> np.ndarray:
    """Finite-sample-corrected quantile over subjects (axis 0), ignoring NaN."""
    n = np.sum(np.isfinite(abs_res), axis=0)
    level = np.minimum(np.ceil((n + 1) * coverage) / np.maximum(n, 1), 1.0)
    out = np.full(abs_res.shape[1:], np.nan)
    it = np.ndindex(*abs_res.shape[1:])
    for idx in it:
        col = abs_res[(slice(None),) + idx]
        col = col[np.isfinite(col)]
        if len(col):
            out[idx] = np.quantile(col, level[idx], method="higher")
    return out


def paired_bootstrap(diff: np.ndarray, n: int, ci: float, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    d = diff[np.isfinite(diff)]
    boots = rng.choice(d, size=(n, len(d)), replace=True).mean(axis=1)
    lo, hi = np.quantile(boots, [(1 - ci) / 2, 1 - (1 - ci) / 2])
    return {"mean_diff": float(d.mean()), "ci_low": float(lo), "ci_high": float(hi),
            "n": int(len(d)), "excludes_zero": bool(hi < 0 or lo > 0)}


# ---------------------------------------------------------------- runner
@dataclass
class Prediction:
    subject: str
    group: str
    split: str
    model: str
    pred: np.ndarray
    lo: np.ndarray
    hi: np.ndarray


def _loso_predictions(names, train, cfg_raw, cache):
    """{model: {subject: pred}} for leave-one-out over ``train``."""
    out = {m: {} for m in names}
    for i, s in enumerate(train):
        tr = train[:i] + train[i + 1:]
        for m in names:
            out[m][s.subject] = M.build(m, cfg_raw, cache).fit(tr).predict(s)
    return out


def run(config: str | Path, workers: int = 4, log=print) -> dict:
    cfg = TaskConfig.from_toml(config)
    raw = cfg.raw
    seed = int(raw["experiment"]["seed"])
    names = list(raw["models"]["order"])
    cover = float(raw["uncertainty"]["nominal_coverage"])
    data = load_dataset(cfg)
    ctrl = [s for s in data if s.group == raw["split"]["train_group"]]
    ood = [s for s in data if s.group in raw["split"]["ood_groups"]]
    log(f"subjects: {len(ctrl)} controls, {len(ood)} out-of-domain")

    # Physical fits: every training set is fitted from the same data-independent
    # starts (defaults + seeded random draws). No fit is initialised from
    # parameters that saw a held-out subject (outer or inner).
    cache = M.PhysicalCache(seed=seed)
    outer = [ctrl[:i] + ctrl[i + 1:] for i in range(len(ctrl))]
    inner = [o[:j] + o[j + 1:] for o in outer for j in range(len(o))]
    prefill_physical(cache, [ctrl] + outer + inner, workers, log)

    preds: list[Prediction] = []
    # Primary: LOSO over controls; intervals from inner-LOSO residuals.
    loso = _loso_predictions(names, ctrl, raw, cache)
    for i, s in enumerate(ctrl):
        tr = outer[i]
        inner_preds = _loso_predictions(names, tr, raw, cache)
        for m in names:
            res = np.stack([np.abs(inner_preds[m][u.subject] - u.y) for u in tr])
            q = conformal_q(res, cover)
            p = loso[m][s.subject]
            preds.append(Prediction(s.subject, s.group, "loso", m, p, p - q, p + q))
        log(f"  LOSO fold {i + 1}/{len(ctrl)} done")

    # Out-of-domain: fit on all controls; intervals from the controls' LOSO residuals.
    for m in names:
        model = M.build(m, raw, cache).fit(ctrl)
        q = conformal_q(np.stack([np.abs(loso[m][u.subject] - u.y) for u in ctrl]), cover)
        for s in ood:
            p = model.predict(s)
            preds.append(Prediction(s.subject, s.group, "ood", m, p, p - q, p + q))
    final_params = cache.get(ctrl).as_dict()
    hybrid_all = M.build("hybrid", raw, cache).fit(ctrl)

    per_subject = _per_subject_table(preds, data, cfg)
    stats = _comparisons(per_subject, raw, seed)
    return {
        "config": raw,
        "per_subject": per_subject,
        "comparisons": stats,
        "physical_params_all_controls": final_params,
        "hybrid_alphas_all_controls": dict(zip(cfg.targets, map(float, hybrid_all.alpha))),
        "predictions": preds,
        "data": data,
        "cfg": cfg,
    }


def _per_subject_table(preds, data, cfg) -> pd.DataFrame:
    by = {s.subject: s for s in data}
    rows = []
    for p in preds:
        s = by[p.subject]
        r_h = rmse(p.pred, s.y, s.t, cfg.horizon_s)
        r_e = rmse(p.pred, s.y, s.t, cfg.early_s)
        w = (s.t >= cfg.horizon_s[0]) & (s.t < cfg.horizon_s[1])
        inside = (s.y[:, w] >= p.lo[:, w]) & (s.y[:, w] <= p.hi[:, w])
        ok = np.isfinite(s.y[:, w])
        row = {"subject": p.subject, "group": p.group, "split": p.split, "model": p.model,
               "rmse_mean": float(np.mean(r_h)), "rmse_early_mean": float(np.mean(r_e)),
               "coverage": float(inside[ok].mean()),
               "width": float(np.nanmean((p.hi - p.lo)[:, w]))}
        for k, v in enumerate(cfg.targets):
            row[f"rmse_{v}"] = float(r_h[k])
            row[f"rmse_early_{v}"] = float(r_e[k])
        rows.append(row)
    return pd.DataFrame(rows)


def _comparisons(ps: pd.DataFrame, raw: dict, seed: int) -> list[dict]:
    n = int(raw["statistics"]["bootstrap_resamples"])
    ci = float(raw["statistics"]["ci"])
    out = []
    for split, groups in (("loso", ("Control",)), ("ood", ("DM", "DMOH")), ("ood", ("DM",)),
                          ("ood", ("DMOH",))):
        sub = ps[(ps.split == split) & ps.group.isin(groups)]
        wide = sub.pivot(index="subject", columns="model", values="rmse_mean")
        for a, b in COMPARISONS:
            r = paired_bootstrap((wide[a] - wide[b]).to_numpy(), n, ci, seed)
            r.update({"split": split, "groups": "+".join(groups), "model": a, "reference": b})
            out.append(r)
    return out


def _git_commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def write(result: dict, out_dir: str | Path) -> list[Path]:
    import scipy

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    ps: pd.DataFrame = result["per_subject"]
    cfg: TaskConfig = result["cfg"]
    ps.to_csv(out / "per_subject.csv", index=False, float_format="%.4f")

    summary = (ps.assign(cohort=np.where(ps.split == "loso", "Control (LOSO)", ps.group + " (OOD)"))
               .groupby(["cohort", "model"])
               .agg(n=("subject", "count"), rmse_median=("rmse_mean", "median"),
                    rmse_q1=("rmse_mean", lambda x: x.quantile(.25)),
                    rmse_q3=("rmse_mean", lambda x: x.quantile(.75)),
                    early_median=("rmse_early_mean", "median"),
                    coverage=("coverage", "mean"), width=("width", "mean"),
                    **{f"rmse_{v}": (f"rmse_{v}", "median") for v in cfg.targets})
               .reset_index())
    summary.to_csv(out / "summary.csv", index=False, float_format="%.4f")

    meta = {
        "experiment": result["config"]["experiment"]["id"],
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git_commit": _git_commit(),
        "neuroflight_version": __version__,
        "python": platform.python_version(),
        "numpy": np.__version__, "scipy": scipy.__version__, "pandas": pd.__version__,
        "physical_params_all_controls": result["physical_params_all_controls"],
        "hybrid_alphas_all_controls": result["hybrid_alphas_all_controls"],
        "comparisons": result["comparisons"],
    }
    (out / "metrics.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    np.savez_compressed(
        out / "predictions.npz",
        **{f"{p.split}/{p.model}/{p.subject}/{k}": getattr(p, k).astype(np.float32)
           for p in result["predictions"] for k in ("pred", "lo", "hi")},
    )
    return [out / "per_subject.csv", out / "summary.csv", out / "metrics.json",
            out / "predictions.npz"]
