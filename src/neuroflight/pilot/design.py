"""Experiment F2: identify the F-16 (with its FCS) and design the recovery loops.

* Nz loop: a -0.2 stick step is fitted as first order plus dead time (FOPDT)
  ``K e^{-theta s} / (tau s + 1)`` on Nz; PI by IMC with
  ``lambda = max(tau, 2 theta)`` of the slowest model.
* Roll loop: a 0.3 aileron step is fitted as first order on roll rate,
  ``Kr / (tau_r s + 1)``; proportional bank control, gain set for a 65 deg phase
  margin on the most demanding model.
Margins of the single gain set are then evaluated on every identified model by a
frequency sweep, with the controller's digital delay (1.5 steps at 120 Hz) added to the
identified dead time.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.optimize import curve_fit

from neuroflight.pilot.verify import trimmed

ID_POINTS = ((15000, 400), (15000, 550), (25000, 400), (25000, 550))
# digital implementation delay of the controller: one 120 Hz step + zero-order hold
IMPL_DELAY_S = 1.5 / 120.0
STICK_STEP, AIL_STEP, T_STEP, T_REC = -0.2, 0.3, 1.0, 6.0


def _record(alt, kcas, prop_out, ail=0.0, elev=0.0, sign=1.0):
    fdm = trimmed(alt, kcas)
    t0, ts, ys = fdm["simulation/sim-time-sec"], [], []
    y0 = None
    while fdm["simulation/sim-time-sec"] - t0 < T_STEP + T_REC:
        t = fdm["simulation/sim-time-sec"] - t0
        on = t >= T_STEP
        fdm["fcs/aileron-cmd-norm"] = ail if on else 0.0
        fdm["fcs/elevator-cmd-norm"] = elev if on else 0.0
        fdm.run()
        y = sign * fdm[prop_out]
        if y0 is None:
            y0 = y
        ts.append(t - T_STEP)
        ys.append(y - y0)
    return np.array(ts), np.array(ys)


def _fopdt(t, k, tau, theta):
    s = np.clip(t - theta, 0, None)
    return k * (1 - np.exp(-s / max(tau, 1e-3)))


def fit_fopdt(t, y, u) -> dict:
    m = t >= 0
    (k, tau, theta), _ = curve_fit(_fopdt, t[m], y[m] / u, p0=(y[m][-1] / u, 0.3, 0.05),
                                   bounds=([-np.inf, 1e-3, 0.0], [np.inf, 10.0, 1.0]))
    resid = y[m] / u - _fopdt(t[m], k, tau, theta)
    r2 = 1 - np.sum(resid ** 2) / np.sum((y[m] / u - np.mean(y[m] / u)) ** 2)
    return {"K": float(k), "tau": float(tau), "theta": float(theta), "r2": float(r2)}


def identify() -> list[dict]:
    out = []
    for alt, kcas in ID_POINTS:
        t, y = _record(alt, kcas, "accelerations/n-pilot-z-norm", elev=STICK_STEP, sign=-1.0)
        nz = fit_fopdt(t, y, STICK_STEP)
        # use the early response only: the roll-rate fit describes the FCS rate command
        t, y = _record(alt, kcas, "velocities/p-rad_sec", ail=AIL_STEP)
        m = t <= 1.5
        roll = fit_fopdt(t[m], np.degrees(y[m]), AIL_STEP)
        out.append({"alt_ft": alt, "kcas": kcas, "nz": nz, "roll": roll})
    return out


def _margins(L, w=np.logspace(-2, 3, 20000)) -> dict:
    h = np.array([L(1j * x) for x in w])
    mag, ph = np.abs(h), np.unwrap(np.angle(h))
    out = {"pm_deg": None, "gm_db": None, "wc": None}
    i = np.where(np.diff(np.sign(mag - 1.0)))[0]
    if len(i):
        out["wc"] = float(w[i[0]])
        out["pm_deg"] = float(180 + math.degrees(ph[i[0]]))
    j = np.where(np.diff(np.sign(ph + math.pi)))[0]
    out["gm_db"] = float(-20 * math.log10(mag[j[0]])) if len(j) else math.inf
    return out


def design(ident: list[dict]) -> dict:
    # Nz loop: plant from stick magnitude (pull positive) to Nz, PI on Nz error
    slow = max(ident, key=lambda r: r["nz"]["tau"] + r["nz"]["theta"])["nz"]
    k, tau, th = -slow["K"], slow["tau"], slow["theta"]     # pull -> +Nz
    lam = max(tau, 2 * th)
    kc, ti = tau / (k * (lam + th)), tau
    # roll loop: bank error -> aileron, plant aileron -> roll rate -> bank (1/s)
    def roll_pm(kphi, r):
        kr, tr = r["roll"]["K"], r["roll"]["tau"]
        return _margins(lambda s: kphi * kr * np.exp(-(r["roll"]["theta"] + IMPL_DELAY_S) * s)
                        / (s * (tr * s + 1)))["pm_deg"]
    kphi = 0.05
    while kphi > 1e-4 and min(roll_pm(kphi, r) for r in ident) < 65.0:
        kphi *= 0.9
    checks = []
    for r in ident:
        p = r["nz"]
        kk, tt, dd = -p["K"], p["tau"], p["theta"] + IMPL_DELAY_S
        nzm = _margins(lambda s: kc * (1 + 1 / (ti * s)) * kk * np.exp(-dd * s) / (tt * s + 1))
        checks.append({"alt_ft": r["alt_ft"], "kcas": r["kcas"],
                       "nz_pm_deg": round(nzm["pm_deg"], 1), "nz_gm_db": round(nzm["gm_db"], 1),
                       "nz_wc": round(nzm["wc"], 2), "roll_pm_deg": round(roll_pm(kphi, r), 1)})
    ok = all(c["nz_pm_deg"] >= 45 and c["nz_gm_db"] >= 6 and c["roll_pm_deg"] >= 60
             for c in checks)
    return {"nz_pi": {"kc": kc, "ti": ti, "lambda": lam}, "roll_p": {"kphi": kphi},
            "margins": checks, "requirements_met": ok}
