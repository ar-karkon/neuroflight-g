"""Reduced-order (0-D) model of the cardiovascular and cerebral response to a
change in the head-to-foot gravity component.

All states are dimensionless and relative to the pre-tilt steady state
(baseline = 1 for levels, 0 for increments). Input: ``gz(t)``, the
head-to-foot component of gravity in g (0 supine, sin 80 deg tilted).

Mechanism chain
---------------
1. Venous pooling: a fraction ``v`` of the shiftable volume moves to the lower
   body with time constant ``tau_v``; its steady state equals gz.
2. Stroke volume falls with pooled volume: SV = 1 - s_v * v.
3. Cardiac output CO = HR * SV; MAP = CO * TPR (normalised Ohm's law).
4. Reflex control: HR = 1 + h and TPR = 1 + r, each a first-order response
   (time constant tau) to two drives: the arterial baroreflex (gain g on the
   MAP error, MAP - 1) and the cardiopulmonary (low-pressure) reflex, which
   senses the loss of central blood volume directly (gain f on pooled
   volume v). The second path explains why HR rises within seconds of tilt,
   before arterial pressure has fallen.
5. Cerebral perfusion pressure CPP = MAP - c_h * gz: the MCA sits above the
   heart, so its pressure falls by the hydrostatic column (c_h is that column
   as a fraction of baseline MAP; roughly 0.2 for 25-30 cm at 80 deg).
6. Cerebral autoregulation: cerebrovascular resistance 1 + c follows CPP
   with gain g_a and time constant tau_a; BFV is proportional to CPP / (1 + c).
7. Tilt-induced hypocapnia (tilt -> ventilation -> lower PaCO2 ->
   cerebral vasoconstriction) is represented as a slow first-order state
   ``q`` driven by gz that scales BFV by (1 - k_q * q). It is a lumped
   surrogate because end-tidal CO2 is not a model input in experiment A.

The model is integrated with an exponential (exact-for-first-order) Euler
step at ``dt`` and sampled at the requested times. Every parameter has a
physiological reading; none is learned from a language model.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, fields

import numpy as np

TARGETS = ("hr_bpm", "map_mmhg", "bfv_mean_cm_s")


@dataclass(frozen=True)
class Params:
    s_v: float = 0.25    # stroke-volume loss per unit pooled volume
    tau_v: float = 10.0  # s, venous pooling
    g_h: float = 2.0     # HR gain on MAP error (arterial baroreflex)
    f_h: float = 0.1     # HR gain on pooled volume (cardiopulmonary reflex)
    tau_h: float = 5.0   # s, HR (vagal/sympathetic mix)
    g_r: float = 1.5     # TPR gain on MAP error
    f_r: float = 0.1     # TPR gain on pooled volume
    tau_r: float = 15.0  # s, vascular (sympathetic)
    c_h: float = 0.2     # hydrostatic head offset / baseline MAP
    g_a: float = 0.8     # autoregulation gain (1 = perfect)
    tau_a: float = 8.0   # s, autoregulation
    k_q: float = 0.05    # BFV reduction from tilt hypocapnia
    tau_q: float = 30.0  # s, ventilatory/CO2 dynamics
    ramp_s: float = 5.0  # s, table transit 0 -> 80 deg (not recorded)

    def to_array(self) -> np.ndarray:
        return np.array([getattr(self, f.name) for f in fields(self)], dtype=float)

    @classmethod
    def from_array(cls, x) -> "Params":
        return cls(*map(float, x))

    def as_dict(self) -> dict:
        return asdict(self)


# Bounds restrict parameters to physiologically plausible ranges so that the
# fit cannot trade, e.g., a very slow baroreflex against very slow pooling.
# Orders of magnitude: venous pooling on tilt ~5-30 s; vagal HR response
# within seconds, sympathetic vascular response ~5-30 s; dynamic cerebral
# autoregulation ~3-15 s; MCA ~25-30 cm above the heart -> c_h ~0.2 at 80 deg
# (0.1-0.3 allowed); tilt tables reach 80 deg in a few seconds.
PARAM_BOUNDS = {
    "s_v": (0.0, 0.8), "tau_v": (2.0, 30.0),
    "g_h": (0.0, 15.0), "f_h": (0.0, 0.6), "tau_h": (1.0, 20.0),
    "g_r": (0.0, 15.0), "f_r": (0.0, 0.6), "tau_r": (3.0, 60.0),
    "c_h": (0.1, 0.3), "g_a": (0.0, 1.2), "tau_a": (2.0, 30.0),
    "k_q": (0.0, 0.3), "tau_q": (5.0, 120.0),
    "ramp_s": (0.5, 15.0),
}
LOWER = np.array([PARAM_BOUNDS[f.name][0] for f in fields(Params)])
UPPER = np.array([PARAM_BOUNDS[f.name][1] for f in fields(Params)])


def _alpha(dt: float, tau: float) -> float:
    return 1.0 - math.exp(-dt / tau)


def integrate(params: Params, gz: np.ndarray, dt: float) -> np.ndarray:
    """Integrate the model for an input sampled every ``dt`` seconds, starting
    from the supine steady state. Returns relative levels (3, n): HR, MAP, BFV
    (1 = supine baseline)."""
    p = params
    av, ah, ar = _alpha(dt, p.tau_v), _alpha(dt, p.tau_h), _alpha(dt, p.tau_r)
    aa, aq = _alpha(dt, p.tau_a), _alpha(dt, p.tau_q)
    v = h = r = c = q = 0.0
    n = len(gz)
    out = np.empty((3, n))
    for i in range(n):
        g = gz[i]
        sv = 1.0 - p.s_v * v
        hr = 1.0 + h
        mapv = hr * sv * (1.0 + r)
        cpp = mapv - p.c_h * g
        bfv = cpp / (1.0 + c) * (1.0 - p.k_q * q)
        out[0, i], out[1, i], out[2, i] = hr, mapv, bfv
        e = mapv - 1.0
        v += (g - v) * av
        h += (-p.g_h * e + p.f_h * v - h) * ah
        r += (-p.g_r * e + p.f_r * v - r) * ar
        c += (p.g_a * (cpp - 1.0) - c) * aa
        q += (g - q) * aq
    return out


class Stepper:
    """One-sample-at-a-time form of :func:`integrate` for streaming use.

    ``step(g)`` returns the relative (HR, MAP, BFV) for input ``g`` and then advances
    the states, with exactly the arithmetic of ``integrate`` so both agree bit for bit.
    """

    def __init__(self, params: Params, dt: float):
        self.p = params
        self.av, self.ah, self.ar = (_alpha(dt, params.tau_v), _alpha(dt, params.tau_h),
                                     _alpha(dt, params.tau_r))
        self.aa, self.aq = _alpha(dt, params.tau_a), _alpha(dt, params.tau_q)
        self.v = self.h = self.r = self.c = self.q = 0.0

    def step(self, g: float) -> tuple[float, float, float]:
        p = self.p
        sv = 1.0 - p.s_v * self.v
        hr = 1.0 + self.h
        mapv = hr * sv * (1.0 + self.r)
        cpp = mapv - p.c_h * g
        bfv = cpp / (1.0 + self.c) * (1.0 - p.k_q * self.q)
        e = mapv - 1.0
        self.v += (g - self.v) * self.av
        self.h += (-p.g_h * e + p.f_h * self.v - self.h) * self.ah
        self.r += (-p.g_r * e + p.f_r * self.v - self.r) * self.ar
        self.c += (p.g_a * (cpp - 1.0) - self.c) * self.aa
        self.q += (g - self.q) * self.aq
        return hr, mapv, bfv


def simulate(params: Params, t: np.ndarray, gz_fn, dt: float = 0.5) -> np.ndarray:
    """Simulate a tilt from the supine steady state at t=0 and return % change.

    ``gz_fn(times) -> gz`` gives the recorded input; the table transit is
    modelled as a linear ramp over ``ramp_s``. ``t`` are sample times (s,
    non-negative, increasing). Returns array (3, len(t)): HR, MAP, BFV in %
    change from the supine baseline.
    """
    t = np.asarray(t, dtype=float)
    n = int(math.ceil(t[-1] / dt)) + 1
    times = np.arange(n) * dt
    gz = np.asarray(gz_fn(times), dtype=float) * np.clip(times / params.ramp_s, 0.0, 1.0)
    out = integrate(params, gz, dt)
    idx = np.clip(np.round(t / dt).astype(int), 0, n - 1)
    return 100.0 * (out[:, idx] - 1.0)


def simulate_series(params: Params, t: np.ndarray, gz: np.ndarray, *, gz0: float | None = None,
                    warmup_s: float = 900.0, dt: float = 0.05) -> np.ndarray:
    """Drive the model with an arbitrary measured input series ``gz`` at times
    ``t`` (e.g. flight telemetry) and return % change relative to the steady
    state at ``gz0`` (default: the first sample).

    The model first settles at ``gz0`` for ``warmup_s`` seconds (from supine,
    through the fitted table ramp), so outputs describe deviations from an
    already-adapted posture — e.g. a seated occupant at about 1 g. ``dt`` is
    small enough to resolve flight inputs that change within a second.
    """
    t = np.asarray(t, dtype=float)
    gz = np.asarray(gz, dtype=float)
    g0 = float(gz[0] if gz0 is None else gz0)
    nw = int(round(warmup_s / dt))
    tw = np.arange(nw) * dt
    warm = g0 * np.clip(tw / params.ramp_s, 0.0, 1.0)
    grid = np.arange(t[0], t[-1] + dt / 2, dt)
    drive = np.interp(grid, t, gz)
    out = integrate(params, np.concatenate([warm, drive]), dt)
    ref = out[:, nw - 1:nw]  # adapted steady state just before the series starts
    rel = out[:, nw:]
    vals = 100.0 * (rel / ref - 1.0)
    return np.vstack([np.interp(t, grid, vals[k]) for k in range(3)])


def step_input(level: float):
    """gz(t) = level for t >= 0 (the tilt as recorded: a step at the marker)."""
    return lambda times: np.full_like(np.asarray(times, dtype=float), level)


def fit(
    t: np.ndarray,
    y: np.ndarray,
    gz_level: float,
    *,
    starts: int = 8,
    seed: int = 0,
    scale: np.ndarray | None = None,
    x0: Params | None = None,
    prior: Params | None = None,
    prior_lambda: float = 0.0,
) -> tuple[Params, float]:
    """Least-squares fit of population parameters to curves ``y`` (3, T) or
    (n_subjects, 3, T) in % change; NaNs are ignored. Each target is
    weighted by 1/scale so HR, MAP and BFV contribute comparably.
    Multiple deterministic random starts guard against local minima.

    With ``prior`` and ``prior_lambda > 0`` the residual vector is extended
    by sqrt(lambda) * (theta - prior) / (upper - lower): a Gaussian-prior /
    ridge penalty that keeps an individual fit near population values when
    the data (e.g. a short calibration window) do not identify a parameter.
    Returns (params, cost)."""
    from scipy.optimize import least_squares

    y = np.asarray(y, dtype=float)
    target = np.nanmean(y, axis=0) if y.ndim == 3 else y
    if scale is None:
        scale = np.maximum(np.nanstd(target, axis=1), 1.0)
    mask = np.isfinite(target)
    gz_fn = step_input(gz_level)

    pri = prior.to_array() if prior is not None else None
    w = math.sqrt(prior_lambda) if prior is not None and prior_lambda > 0 else 0.0

    def resid(x):
        pred = simulate(Params.from_array(x), t, gz_fn)
        r = ((pred - target) / scale[:, None])[mask]
        if w:
            r = np.concatenate([r, w * (x - pri) / (UPPER - LOWER)])
        return r

    rng = np.random.default_rng(seed)
    first = x0.to_array() if x0 is not None else Params().to_array()
    x0s = [first] + [
        LOWER + rng.uniform(0.05, 0.6, size=LOWER.size) * (UPPER - LOWER) for _ in range(starts - 1)
    ]
    best = None
    for start in x0s:
        r = least_squares(resid, np.clip(start, LOWER, UPPER), bounds=(LOWER, UPPER),
                          x_scale="jac", max_nfev=400)
        if best is None or r.cost < best.cost:
            best = r
    return Params.from_array(best.x), float(best.cost)
