"""Experiment A2 (exploratory): predict the rest of a subject's tilt response
after observing its first T_cal seconds. Protocol: docs/validation.md."""

from __future__ import annotations

import json
import tomllib
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from neuroflight.biomedical import hemodynamics as hm
from neuroflight.ml.dataset import SubjectCurves, TaskConfig, load_dataset
from neuroflight.ml.evaluation import _git_commit, paired_bootstrap

COMPARISONS = (("physical_individual", "mean_offset"), ("physical_individual", "mean_scaled"),
               ("physical_individual", "physical_population"), ("mean_offset", "mean_curve"),
               # post-hoc (added after the registered run; see docs/validation.md)
               ("physical_individual_guarded", "mean_offset"),
               ("physical_individual_guarded", "mean_scaled"),
               ("physical_individual_guarded", "physical_population"))

# Post-hoc stability guard: an individual fit is rejected (population
# parameters used instead) if its simulated response over the full horizon
# leaves +/-GUARD_MAX_PCT or is non-finite.
GUARD_MAX_PCT = 60.0


def _scale(curve: np.ndarray) -> np.ndarray:
    return np.maximum(np.nanstd(curve, axis=1), 1.0)


def mean_offset(pop: np.ndarray, y: np.ndarray, cal: np.ndarray) -> np.ndarray:
    off = np.nanmean(y[:, cal] - pop[:, cal], axis=1)
    return pop + off[:, None]


def mean_scaled(pop: np.ndarray, y: np.ndarray, cal: np.ndarray) -> np.ndarray:
    """Least-squares gain over calibration samples where both curves are finite."""
    p, o = pop[:, cal], y[:, cal]
    ok = np.isfinite(p) & np.isfinite(o)
    num = np.sum(np.where(ok, p * o, 0.0), axis=1)
    den = np.sum(np.where(ok, p * p, 0.0), axis=1)
    gain = np.where(den > 1e-9, num / den, 1.0)
    return pop * gain[:, None]


def _individual_job(args):
    t_cal, y_cal, g, prior_arr, lam, scale, seed = args
    prior = hm.Params.from_array(prior_arr)
    p, _ = hm.fit(t_cal, y_cal, g, starts=1, seed=seed, x0=prior, prior=prior,
                  prior_lambda=lam, scale=scale)
    return p.to_array()


def run(config: str | Path, workers: int = 4, log=print) -> dict:
    cfg_a2 = tomllib.loads(Path(config).read_text())
    base = TaskConfig.from_toml(cfg_a2["experiment"]["base_config"])
    seed = int(cfg_a2["experiment"]["seed"])
    data = load_dataset(base)
    ctrl = [s for s in data if s.group == "Control"]
    t = ctrl[0].t
    lams = [cfg_a2["physical_individual"]["prior_lambda_primary"],
            *cfg_a2["physical_individual"]["prior_lambda_sensitivity"]]

    # Population references: LOSO for controls, all controls for DM/DMOH.
    def pop_train(s: SubjectCurves) -> list[SubjectCurves]:
        return [u for u in ctrl if u.subject != s.subject] if s.group == "Control" else ctrl

    keys = {}
    for s in data:
        k = frozenset(u.subject for u in pop_train(s))
        keys.setdefault(k, pop_train(s))
    log(f"fitting {len(keys)} population physical models")
    # Each population fit starts from data-independent values, so a held-out
    # control never influences its own population parameters via initialisation.
    jobs = [(t, np.stack([u.y for u in tr]), float(np.max(tr[0].gz)), None, 0.0, None, seed)
            for tr in keys.values()]

    pop_params = {}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        res = list(ex.map(_population_job, jobs))
    for k, arr in zip(keys, res):
        pop_params[k] = hm.Params.from_array(arr)

    rows, preds, guard_log = [], {}, []
    for t_cal in cfg_a2["task"]["calibration_s"]:
        cal = t < t_cal
        ev = (t >= t_cal) & (t < cfg_a2["task"]["evaluate_to_s"])
        ind_jobs, meta = [], []
        for s in data:
            tr = pop_train(s)
            k = frozenset(u.subject for u in tr)
            pop_curve = np.nanmean(np.stack([u.y for u in tr]), axis=0)
            pp = pop_params[k]
            g = float(np.max(s.gz))
            base_preds = {
                "mean_curve": pop_curve,
                "mean_offset": mean_offset(pop_curve, s.y, cal),
                "mean_scaled": mean_scaled(pop_curve, s.y, cal),
                "physical_population": hm.simulate(pp, t, hm.step_input(g)),
            }
            for m, p in base_preds.items():
                preds[(t_cal, m, s.subject)] = p
            for lam in lams:
                ind_jobs.append((t[cal], s.y[:, cal], g, pp.to_array(), float(lam),
                                 _scale(pop_curve), seed))
                meta.append((s, lam, g))
        log(f"T_cal={t_cal:.0f}s: fitting {len(ind_jobs)} individual models")
        with ProcessPoolExecutor(max_workers=workers) as ex:
            fits = list(ex.map(_individual_job, ind_jobs, chunksize=2))
        for (s, lam, g), arr in zip(meta, fits):
            name = "physical_individual" if lam == lams[0] else f"physical_individual_l{lam:g}"
            with np.errstate(all="ignore"):
                p_ind = hm.simulate(hm.Params.from_array(arr), t, hm.step_input(g))
            preds[(t_cal, name, s.subject)] = p_ind
            if lam == lams[0]:
                ok = np.all(np.isfinite(p_ind)) and np.nanmax(np.abs(p_ind)) <= GUARD_MAX_PCT
                guard_log.append({"t_cal_s": t_cal, "subject": s.subject, "accepted": bool(ok)})
                preds[(t_cal, "physical_individual_guarded", s.subject)] = (
                    p_ind if ok else preds[(t_cal, "physical_population", s.subject)])
        for s in data:
            for (tc, m, sid), p in preds.items():
                if tc != t_cal or sid != s.subject:
                    continue
                r = np.sqrt(np.nanmean((p[:, ev] - s.y[:, ev]) ** 2, axis=1))
                rows.append({"t_cal_s": t_cal, "subject": s.subject, "group": s.group, "model": m,
                             "rmse_mean": float(r.mean()),
                             **{f"rmse_{v}": float(r[i]) for i, v in enumerate(base.targets)}})
    ps = pd.DataFrame(rows)
    stats = []
    n = int(cfg_a2["statistics"]["bootstrap_resamples"])
    ci = float(cfg_a2["statistics"]["ci"])
    for t_cal in cfg_a2["task"]["calibration_s"]:
        for groups in (("Control",), ("DM",), ("DMOH",), ("DM", "DMOH")):
            sub = ps[(ps.t_cal_s == t_cal) & ps.group.isin(groups)]
            wide = sub.pivot(index="subject", columns="model", values="rmse_mean")
            for a, b in COMPARISONS:
                r = paired_bootstrap((wide[a] - wide[b]).to_numpy(), n, ci, seed)
                r.update({"t_cal_s": t_cal, "groups": "+".join(groups), "model": a,
                          "reference": b})
                stats.append(r)
    return {"config": cfg_a2, "per_subject": ps, "comparisons": stats, "targets": base.targets,
            "lambdas": lams, "guard": guard_log}


def _population_job(args):
    t, y, g, _x0_unused, _lam, _scale_unused, seed = args
    p, _ = hm.fit(t, y, g, starts=8, seed=seed)
    return p.to_array()


def write(result: dict, out_dir: str | Path) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    ps = result["per_subject"]
    ps.to_csv(out / "per_subject.csv", index=False, float_format="%.4f")
    cohort = np.where(ps.group == "Control", "Control (LOSO pop.)", ps.group + " (pop. = controls)")
    summ = (ps.assign(cohort=cohort).groupby(["t_cal_s", "cohort", "model"])
            .agg(n=("subject", "count"), rmse_median=("rmse_mean", "median"),
                 rmse_q1=("rmse_mean", lambda x: x.quantile(.25)),
                 rmse_q3=("rmse_mean", lambda x: x.quantile(.75)),
                 **{f"rmse_{v}": (f"rmse_{v}", "median") for v in result["targets"]})
            .reset_index())
    summ.to_csv(out / "summary.csv", index=False, float_format="%.4f")
    meta = {"experiment": result["config"]["experiment"]["id"],
            "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "git_commit": _git_commit(), "lambdas": result["lambdas"],
            "guard_max_pct": GUARD_MAX_PCT, "guard": result["guard"],
            "comparisons": result["comparisons"]}
    (out / "metrics.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    order = (["mean_curve", "mean_offset", "mean_scaled", "physical_population",
              "physical_individual"] + [f"physical_individual_l{l:g}" for l in result["lambdas"][1:]]
             + ["physical_individual_guarded"])
    lines = [f"# Experiment A2 (exploratory) — `{meta['experiment']}`", "",
             f"Commit `{(meta['git_commit'] or 'unknown')[:10]}`. RMSE of % change over "
             "[T_cal, 240) s, mean of HR, MAP, BFV; median over subjects. Lower is better.", "",
             "`physical_individual_guarded` is a **post-hoc** variant (added after the "
             "registered run showed unstable individual fits): fits whose simulated response "
             f"leaves ±{GUARD_MAX_PCT:.0f} % fall back to population parameters. Paired "
             "comparisons use means, which unstable fits dominate; medians are robust.", ""]
    g = pd.DataFrame(result["guard"])
    for t_cal, gg in g.groupby("t_cal_s"):
        lines.append(f"Guard at T_cal = {t_cal:.0f} s: {int((~gg.accepted).sum())} of {len(gg)} "
                     f"individual fits rejected ({', '.join(gg[~gg.accepted].subject) or 'none'}).")
    lines.append("")
    for t_cal, g1 in summ.groupby("t_cal_s"):
        lines += [f"## T_cal = {t_cal:.0f} s", "",
                  "| Cohort | " + " | ".join(order) + " |",
                  "| --- | " + " | ".join("---" for _ in order) + " |"]
        for c, g2 in g1.groupby("cohort"):
            g2 = g2.set_index("model")
            cells = [f"{g2.loc[m, 'rmse_median']:.2f}" if m in g2.index else "—" for m in order]
            lines.append(f"| {c} (n={int(g2.n.iloc[0])}) | " + " | ".join(cells) + " |")
        lines.append("")
    lines += ["## Paired comparisons (model − reference; negative = model better)", "",
              "| T_cal | Cohort | Model | Reference | Mean diff | 95 % CI | n |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for c in result["comparisons"]:
        d, ci = f"{c['mean_diff']:+.2f}", f"{c['ci_low']:+.2f} to {c['ci_high']:+.2f}"
        if c["excludes_zero"]:
            d, ci = f"**{d}**", f"**{ci}**"
        lines.append(f"| {c['t_cal_s']:.0f} | {c['groups']} | {c['model']} | {c['reference']} | "
                     f"{d} | {ci} | {c['n']} |")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return [out / "per_subject.csv", out / "summary.csv", out / "metrics.json", out / "report.md"]
