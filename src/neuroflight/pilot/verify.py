"""Experiment F1: verification of JSBSim's F-16 model (trim, load limit, roll).

Verification only: the model is checked against itself and against the 9 g limit
stated in its own FCS section, not against flight-test data.
"""

from __future__ import annotations

import jsbsim

ALTS_FT = (5000, 15000, 25000, 35000)
KCAS = (300, 400, 500, 600)
G_LIMIT = 9.0
G_FLAG = 9.5


def trimmed(alt_ft: float, kcas: float):
    fdm = jsbsim.FGFDMExec(None)
    fdm.set_debug_level(0)
    fdm.load_model("f16")
    fdm["ic/h-sl-ft"], fdm["ic/vc-kts"] = alt_ft, kcas
    fdm["ic/lat-geod-deg"], fdm["ic/long-gc-deg"] = 0.5, 0.5
    fdm.run_ic()
    fdm["propulsion/set-running"] = -1
    fdm["gear/gear-cmd-norm"] = 0.0
    fdm["fcs/throttle-cmd-norm"] = 0.8
    fdm["simulation/do_simple_trim"] = 1
    return fdm


def _nz(fdm) -> float:
    return -fdm["accelerations/n-pilot-z-norm"]


def _hold(fdm, seconds: float, ail: float = 0.0, elev: float = 0.0):
    t_end = fdm["simulation/sim-time-sec"] + seconds
    while fdm["simulation/sim-time-sec"] < t_end:
        fdm["fcs/aileron-cmd-norm"], fdm["fcs/elevator-cmd-norm"] = ail, elev
        fdm.run()
        yield fdm


def v1_trim(alt, kcas) -> dict:
    row = {"alt_ft": alt, "kcas": kcas}
    try:
        fdm = trimmed(alt, kcas)
    except Exception as e:  # JSBSim raises when trim fails
        return {**row, "converged": False, "error": str(e)[:80], "pass": False}
    row.update(converged=True, alpha_deg=round(fdm["aero/alpha-deg"], 2),
               throttle=round(fdm["fcs/throttle-cmd-norm"], 3),
               elevator_deg=round(fdm["fcs/elevator-pos-deg"], 2))
    h0, worst = fdm["position/h-sl-ft"], 0.0
    for f in _hold(fdm, 10.0, elev=0.0):
        worst = max(worst, abs(_nz(f) - 1.0))
    dh = fdm["position/h-sl-ft"] - h0
    row.update(dh_10s_ft=round(dh, 1), max_nz_dev=round(worst, 3),
               **{"pass": abs(dh) < 150 and worst < 0.05})
    return row


def v2_load(alt, kcas) -> dict:
    try:
        fdm = trimmed(alt, kcas)
    except Exception:
        return {"alt_ft": alt, "kcas": kcas, "peak_nz": None, "flag": None}
    peak = max(_nz(f) for f in _hold(fdm, 10.0, elev=-1.0))
    return {"alt_ft": alt, "kcas": kcas, "peak_nz": round(peak, 2),
            "flag": peak > G_FLAG}


def v3_roll(alt, kcas) -> dict:
    try:
        fdm = trimmed(alt, kcas)
    except Exception:
        return {"alt_ft": alt, "kcas": kcas, "peak_p_deg_s": None}
    import math
    peak = max(abs(math.degrees(f["velocities/p-rad_sec"])) for f in _hold(fdm, 3.0, ail=1.0))
    return {"alt_ft": alt, "kcas": kcas, "peak_p_deg_s": round(peak, 1)}


def run_all() -> dict:
    grid = [(a, v) for a in ALTS_FT for v in KCAS]
    return {"v1_trim": [v1_trim(*g) for g in grid],
            "v2_load": [v2_load(*g) for g in grid],
            "v3_roll": [v3_roll(*g) for g in grid]}
