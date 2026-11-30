"""Experiment F3/F4: Monte Carlo of G-LOC-aware recovery across the flight envelope.

Pre-registered in ``docs/validation.md`` (experiment F). One case = one sampled
flight condition, manoeuvre and virtual pilot; every case is flown under every
strategy with identical pilot inputs until a takeover.
"""

from __future__ import annotations

import csv
import json
import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

import jsbsim
import numpy as np

from neuroflight.pilot.gloc import ExposureTracker, VirtualPilot

SEED = 20261130
N_CASES = 400
DURATION_S = 70.0
SAMPLE_DT = 0.05
DETECT_DELAY_S = 2.0
STRATEGIES = ("S0", "S1", "S1v1", "S2", "S3", "S4")

# Whinnery, Forster & Rogers 2014, Table 2: absolute incapacitation by offset rate
# (lower bound G/s, mean s, SD s)
ABSINCAP_BY_OFFSET = [(0.10, 13.62, 5.26), (0.5, 11.26, 5.22), (1.0, 8.60, 4.05),
                      (1.5, 7.70, 3.39)]


@dataclass(frozen=True)
class Case:
    id: int
    alt_ft: float
    kcas: float
    bank_deg: float
    pull: float
    ramp_s: float
    hold_s: float
    z: float
    z_inc: float


def sample_cases(n: int = N_CASES, seed: int = SEED) -> list[Case]:
    rng = np.random.default_rng(seed)
    return [Case(i, float(rng.uniform(8000, 30000)), float(rng.uniform(350, 550)),
                 float(rng.uniform(60, 135)), float(rng.uniform(0.4, 1.0)),
                 float(rng.uniform(0, 20)), float(rng.uniform(15, 40)),
                 float(np.clip(rng.normal(), -2.5, 2.5)), float(rng.normal()))
            for i in range(n)]


def absincap_s(offset_g_s: float, z: float) -> float:
    row = ABSINCAP_BY_OFFSET[0]
    for r in ABSINCAP_BY_OFFSET:
        if offset_g_s >= r[0]:
            row = r
    return max(1.0, row[1] + z * row[2])


T_PULL = 3.0


def pilot_stick(c: Case, t: float, phi: float) -> tuple[float, float]:
    """Roll to the bank target (simple bank hold), then pull with the drawn onset."""
    if t >= T_PULL + c.hold_s:
        return 0.0, 0.0
    ail = max(-0.6, min(0.6, 0.02 * (c.bank_deg - phi)))
    if t < T_PULL:
        return ail, 0.0
    frac = 1.0 if c.ramp_s <= 0 else min(1.0, (t - T_PULL) / c.ramp_s)
    return ail, -c.pull * frac


def _make_fdm(c: Case):
    fdm = jsbsim.FGFDMExec(None)
    fdm.set_debug_level(0)
    fdm.load_model("f16")
    fdm["ic/h-sl-ft"], fdm["ic/vc-kts"] = c.alt_ft, c.kcas
    fdm["ic/lat-geod-deg"], fdm["ic/long-gc-deg"] = 0.5, 0.5
    fdm.run_ic()
    fdm["propulsion/set-running"] = -1
    fdm["gear/gear-cmd-norm"] = 0.0
    fdm["fcs/throttle-cmd-norm"] = 0.8
    fdm["simulation/do_simple_trim"] = 1
    return fdm


def fly(c: Case, strategy: str, gains: dict) -> dict:
    from neuroflight.pilot.sim import TAKEOVER_MARGIN_G, Recovery, RecoveryPI

    truth_pilot = VirtualPilot(z=c.z)
    truth, pop = ExposureTracker(truth_pilot), ExposureTracker(VirtualPilot(z=0.0))
    try:
        fdm = _make_fdm(c)
    except Exception as e:
        return {"case": c.id, "strategy": strategy, "error": f"trim: {e}"[:60]}
    dt = fdm.get_delta_t()
    per = max(1, int(round(SAMPLE_DT / dt)))
    g_lim = truth_pilot.threshold_g - TAKEOVER_MARGIN_G
    rec = (Recovery(dt, g_lim) if strategy == "S1v1"
           else RecoveryPI(dt, g_lim, gains["kc"], gains["ti"], gains["kphi"]))
    control, k = "pilot", 0
    t_gloc = t_take = alt_take = t_level = None
    gz_at_gloc, above5 = None, 0.0
    min_alt, max_gz, impact = c.alt_ft, 1.0, False
    min_alt_after = math.inf
    offset_ref = None
    ail = elev = 0.0
    while True:
        t = fdm["simulation/sim-time-sec"]
        if t >= DURATION_S:
            break
        if fdm["position/h-agl-ft"] <= 0.0:
            impact = True
            break
        nz = -fdm["accelerations/n-pilot-z-norm"]
        phi = fdm["attitude/phi-deg"]
        if k % per == 0:
            sdt = per * dt
            st = truth.update(t, nz, sdt)
            ps = pop.update(t, nz, sdt)
            max_gz, min_alt = max(max_gz, nz), min(min_alt, fdm["position/h-sl-ft"])
            above5 = above5 + sdt if nz >= 5.0 else 0.0
            if st.gloc and t_gloc is None:
                t_gloc, gz_at_gloc = t, nz
            if t_gloc is not None and offset_ref is None and t >= t_gloc + 3.0:
                offset_ref = max(0.0, (gz_at_gloc - nz) / 3.0)
            if control == "pilot":
                trig = {"S0": False, "S1": ps.index >= 0.5, "S1v1": ps.index >= 0.5,
                        "S2": nz >= 7.5, "S3": above5 >= 3.0,
                        "S4": t_gloc is not None and t >= t_gloc + DETECT_DELAY_S}[strategy]
                if trig:
                    control, t_take, alt_take = "auto", t, fdm["position/h-sl-ft"]
            if control == "auto":
                min_alt_after = min(min_alt_after, fdm["position/h-sl-ft"])
            if control == "auto" and t_level is None and abs(phi) < 10.0:
                t_level = t
        if control == "pilot":
            ail, elev = (0.0, 0.0) if t_gloc is not None else pilot_stick(c, t, phi)
        else:
            ail, elev = rec.command(fdm)
        fdm["fcs/aileron-cmd-norm"], fdm["fcs/elevator-cmd-norm"] = ail, elev
        fdm.run()
        k += 1
    return {
        "case": c.id, "strategy": strategy, "gloc": t_gloc is not None, "t_gloc": t_gloc,
        "takeover": t_take is not None, "t_takeover": t_take,
        "alt_loss_ft": (None if t_take is None
                        else round(alt_take - min(min_alt_after, alt_take), 1)),
        "t_to_wings_level": (None if t_take is None or t_level is None
                             else round(t_level - t_take, 2)),
        "ground_impact": impact, "t_end": round(fdm["simulation/sim-time-sec"], 2),
        "max_gz": round(max_gz, 2), "min_alt_ft": round(min_alt, 1),
        "offset_g_s": None if offset_ref is None else round(offset_ref, 2),
        "absincap_s": (None if offset_ref is None else round(absincap_s(offset_ref, c.z_inc), 2)),
    }


def _job(args):
    c, s, gains = args
    return fly(c, s, gains)


def run(gains: dict, n: int = N_CASES, workers: int = 4) -> tuple[list[Case], list[dict]]:
    cases = sample_cases(n)
    jobs = [(c, s, gains) for c in cases for s in STRATEGIES]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_job, jobs, chunksize=4))
    return cases, rows


# ------------------------------------------------------------------ analysis
def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def mcnemar_exact(b: int, c: int) -> float:
    from scipy.stats import binomtest
    return 1.0 if b + c == 0 else float(binomtest(b, b + c, 0.5).pvalue)


def analyse(cases: list[Case], rows: list[dict]) -> dict:
    from scipy.stats import wilcoxon
    by = {(r["case"], r["strategy"]): r for r in rows}
    ok = [c.id for c in cases if all("error" not in by[(c.id, s)] for s in STRATEGIES)]
    s0 = {i: by[(i, "S0")] for i in ok}
    gl0 = [i for i in ok if s0[i]["gloc"]]
    nogl0 = [i for i in ok if not s0[i]["gloc"]]
    out = {"cases": len(cases), "valid_cases": len(ok), "s0_gloc": len(gl0),
           "cases_peak_over_9g_s0": sum(s0[i]["max_gz"] > 9.0 for i in ok), "strategies": {}}
    for s in STRATEGIES:
        r = {i: by[(i, s)] for i in ok}
        prevented = sum(not r[i]["gloc"] for i in gl0)
        losses = [r[i]["alt_loss_ft"] for i in ok if r[i]["alt_loss_ft"] is not None]
        lvl = [r[i]["t_to_wings_level"] for i in ok if r[i]["t_to_wings_level"] is not None]
        out["strategies"][s] = {
            "gloc_rate": round(sum(r[i]["gloc"] for i in ok) / len(ok), 4),
            "prevention": prevented, "prevention_of": len(gl0),
            "prevention_rate": round(prevented / len(gl0), 4) if gl0 else None,
            "prevention_ci": [round(x, 4) for x in wilson(prevented, len(gl0))],
            "unnecessary_takeovers": sum(r[i]["takeover"] for i in nogl0),
            "unnecessary_of": len(nogl0),
            "unnecessary_rate": round(sum(r[i]["takeover"] for i in nogl0) / len(nogl0), 4)
            if nogl0 else None,
            "ground_impact_rate": round(sum(r[i]["ground_impact"] for i in ok) / len(ok), 4),
            "alt_loss_median_ft": round(float(np.median(losses)), 0) if losses else None,
            "alt_loss_p90_ft": round(float(np.percentile(losses, 90)), 0) if losses else None,
            "wings_level_median_s": round(float(np.median(lvl)), 2) if lvl else None,
        }
    # HF1
    p1 = out["strategies"]["S1"]
    out["HF1_supported"] = bool(p1["prevention_rate"] is not None and p1["prevention_rate"] >= 0.9
                                and p1["prevention_ci"][0] >= 0.8)
    # HF2: paired McNemar on S0-G-LOC cases (prevented vs not), S1 vs S2 and S1 vs S3
    out["HF2"] = {}
    for other in ("S2", "S3"):
        b = sum((not by[(i, "S1")]["gloc"]) and by[(i, other)]["gloc"] for i in gl0)
        c = sum(by[(i, "S1")]["gloc"] and (not by[(i, other)]["gloc"]) for i in gl0)
        p = mcnemar_exact(b, c)
        out["HF2"][other] = {"s1_only_prevents": b, "other_only_prevents": c,
                             "p": p, "s1_better": bool(b > c and p < 0.025)}
    # HF3: among S0 cases with G-LOC that hit the ground, S4 ground impact
    gi0 = [i for i in gl0 if s0[i]["ground_impact"]]
    s4_imp = sum(by[(i, "S4")]["ground_impact"] for i in gi0)
    out["HF3"] = {"s0_gloc_impacts": len(gi0), "s4_impacts": s4_imp,
                  "rate": round(s4_imp / len(gi0), 4) if gi0 else None,
                  "supported": bool(gi0) and s4_imp / len(gi0) <= 0.05}
    # S0 G-LOC: time to impact vs absolute incapacitation
    tti = [(s0[i]["t_end"] - s0[i]["t_gloc"], s0[i]["absincap_s"]) for i in gi0]
    out["S0_gloc_time_to_impact"] = {
        "n": len(tti),
        "median_s": round(float(np.median([a for a, _ in tti])), 1) if tti else None,
        "impact_before_waking": sum(1 for a, b in tti if b is not None and a < b),
        "of_s0_gloc": len(gl0)}
    # HF4: altitude loss, designed (S1) vs v1 (S1v1), paired where both took over
    pairs = [(by[(i, "S1")]["alt_loss_ft"], by[(i, "S1v1")]["alt_loss_ft"]) for i in ok
             if by[(i, "S1")]["alt_loss_ft"] is not None
             and by[(i, "S1v1")]["alt_loss_ft"] is not None]
    if len(pairs) >= 10:
        d = [a - b for a, b in pairs]
        w = wilcoxon([a for a, _ in pairs], [b for _, b in pairs])
        out["HF4"] = {"n": len(pairs), "median_diff_ft": round(float(np.median(d)), 1),
                      "p": float(w.pvalue),
                      "designed_better": bool(np.median(d) < 0 and w.pvalue < 0.05)}
    return out


def write(cases, rows, summary, design_res, verify_res, out_dir) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "cases.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(asdict(cases[0])))
        w.writeheader()
        w.writerows(asdict(c) for c in cases)
    keys = sorted({k for r in rows for k in r})
    with open(out / "runs.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, keys)
        w.writeheader()
        w.writerows(rows)
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    (out / "design.json").write_text(json.dumps(design_res, indent=1) + "\n")
    (out / "verification.json").write_text(json.dumps(verify_res, indent=1) + "\n")
    return [out / n for n in ("cases.csv", "runs.csv", "summary.json", "design.json",
                              "verification.json")]
