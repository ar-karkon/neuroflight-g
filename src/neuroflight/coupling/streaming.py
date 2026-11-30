"""Online (streaming) coupling of telemetry to the frozen physiology model.

``StreamingCoupler.push(t, gz)`` consumes telemetry samples as they are produced and
returns coupled output rows as soon as the model has advanced past them (at most one
model step, 0.05 s, behind). After ``finish()`` the outputs equal
:func:`neuroflight.coupling.flight_physiology.couple` on the same telemetry to within
floating-point round-off (criterion L4, experiment E).

Validity labels are **causal**: the rate check uses a trailing mean and a backward
difference, so a label never depends on future input. The offline labels use a centred
window and can differ near input changes (reported as L5).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np

from neuroflight.biomedical import hemodynamics as hm
from neuroflight.coupling.flight_physiology import (GZ_TOLERANCE, RATE_WINDOW_S,
                                                    history_window_s)

DT = 0.05          # same grid step as hm.simulate_series
WARMUP_S = 900.0   # same adaptation period


@dataclass
class CoupledRow:
    t_s: float
    gz_pilot_g: float
    hr_pct: float
    map_pct: float
    bfv_pct: float
    in_domain: bool
    in_domain_strict: bool
    out_of_domain_reason: str


class StreamingCoupler:
    def __init__(self, params: hm.Params, validity: dict, sample_dt: float, dt: float = DT,
                 warmup_s: float = WARMUP_S):
        self.p, self.validity, self.dt = params, validity, dt
        self.warmup_s = warmup_s
        self.window_n = max(1, int(round(RATE_WINDOW_S / sample_dt)))
        self.hist_s = history_window_s(params)
        self.stepper: hm.Stepper | None = None
        self.ref: np.ndarray | None = None
        self.t0: float | None = None
        self.k = 0                     # next grid index to compute
        self.grid_t: list[float] = []  # computed grid times
        self.grid_v: list[np.ndarray] = []
        self.samples: list[tuple[float, float]] = []  # (t, gz) received
        self.pending: deque[int] = deque()            # sample indices not yet emitted
        self.labels: list[tuple[bool, str]] = []
        self._smooth_buf: deque[float] = deque(maxlen=self.window_n)
        self._prev_smooth: tuple[float, float] | None = None
        self._last_bad = -np.inf

    # ------------------------------------------------------------ labels
    def _label(self, t: float, gz: float) -> tuple[bool, str]:
        v = self.validity
        lo, hi = v["gz_min_g"], v["gz_max_g"] + GZ_TOLERANCE
        self._smooth_buf.append(gz)
        sm = sum(self._smooth_buf) / len(self._smooth_buf)
        rate = 0.0
        if self._prev_smooth is not None and t > self._prev_smooth[0]:
            rate = abs(sm - self._prev_smooth[1]) / (t - self._prev_smooth[0])
        self._prev_smooth = (t, sm)
        r = []
        if not lo <= gz <= hi:
            r.append("gz_level")
        if rate > v["max_rate_g_per_s"]:
            r.append("gz_rate")
        if t - self.t0 > v["horizon_s"]:
            r.append("horizon")
        return (not r), ",".join(r)

    # ------------------------------------------------------------ model
    def _start(self, t0: float, gz0: float) -> None:
        self.t0 = t0
        self.stepper = hm.Stepper(self.p, self.dt)
        nw = int(round(self.warmup_s / self.dt))
        tw = np.arange(nw) * self.dt
        warm = gz0 * np.clip(tw / self.p.ramp_s, 0.0, 1.0)
        out = None
        for g in warm:
            out = self.stepper.step(float(g))
        self.ref = np.array(out)

    def _advance(self, upto: float, final: bool = False) -> None:
        """Compute grid points with time <= ``upto`` (all remaining ones if final).

        Called after every new sample, so each pending grid point lies at or before the
        newest sample and needs only the last two samples for interpolation (the same
        neighbours ``np.interp`` picks over the full series)."""
        ts = np.array([s[0] for s in self.samples[-2:]])
        gs = np.array([s[1] for s in self.samples[-2:]])
        while True:
            tk = self.t0 + self.k * self.dt
            if (not final and tk > upto) or (final and tk >= upto):
                break
            g = float(np.interp(tk, ts, gs))
            out = np.array(self.stepper.step(g))
            self.grid_t.append(tk)
            self.grid_v.append(100.0 * (out / self.ref - 1.0))
            self.k += 1

    def _emit(self, final: bool = False) -> list[CoupledRow]:
        from bisect import bisect_right

        rows = []
        while self.pending:
            i = self.pending[0]
            t, gz = self.samples[i]
            if not final and (not self.grid_t or self.grid_t[-1] < t):
                break  # need the grid point at or after t (or the end of input)
            j = bisect_right(self.grid_t, t)
            lo, hi = max(0, j - 1), min(len(self.grid_t), j + 1)
            gt = np.array(self.grid_t[lo:hi])
            gv = np.array(self.grid_v[lo:hi])
            vals = [float(np.interp(t, gt, gv[:, c])) for c in range(3)]
            ok, reason = self.labels[i]
            strict = ok and t - self._bad_times[i] > self.hist_s
            rows.append(CoupledRow(t, gz, *vals, ok, strict, reason))
            self.pending.popleft()
        return rows

    def push(self, t: float, gz: float) -> list[CoupledRow]:
        if self.t0 is None:
            self._start(t, gz)
            self._bad_times: list[float] = []
        self.samples.append((t, gz))
        ok, reason = self._label(t, gz)
        self.labels.append((ok, reason))
        if not ok:
            self._last_bad = t
        self._bad_times.append(self._last_bad)
        self.pending.append(len(self.samples) - 1)
        # grid points up to t can be interpolated from the samples received so far
        self._advance(t)
        return self._emit()

    def finish(self) -> list[CoupledRow]:
        """Flush at end of input: the offline grid extends to t_end + dt/2 with the last
        input held, exactly as ``np.interp`` clamps in ``simulate_series``."""
        if self.t0 is None:
            return []
        t_end = self.samples[-1][0]
        self._advance(t_end + self.dt / 2, final=True)
        return self._emit(final=True)
