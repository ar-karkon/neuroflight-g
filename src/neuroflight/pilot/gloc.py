"""G-LOC exposure index for a virtual pilot, from published centrifuge statistics.

Source: Whinnery T, Forster EM. The +Gz-induced loss of consciousness curve.
Extreme Physiology & Medicine 2013;2:19. doi:10.1186/2046-7648-2-19 (open access).
The paper summarises 888 G-LOC episodes on USAF and US Navy centrifuges (1978-1992),
mostly in experienced military fighter pilots. Its Tables 1-3 give the loss-of-
consciousness induction time (LOCINDTI: from the onset of +Gz stress to unconsciousness)
by +Gz level and by onset rate. Those tables are copied below. They are the only
pilot data in this module.

What the index is: while +Gz stays at or above ``threshold_g``, the index rises by
``dt / T(G)``. ``T(G)`` is the LOCINDTI of the virtual pilot at the current +Gz level.
At 1.0 the virtual pilot reaches the mean (or chosen-percentile) induction time of
centrifuge subjects who lost consciousness at that level.

What it is not: a prediction that a real person will or will not lose consciousness.
The tables are conditional on G-LOC having occurred, mix relaxed and protected
(anti-G suit, straining) subjects, and give no individual tolerance. Recovery below the
threshold is not described by the source; it is an explicit model assumption
(``recovery_tau_s``).
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass

SOURCE = ("Whinnery T, Forster EM. The +Gz-induced loss of consciousness curve. "
          "Extreme Physiol Med. 2013;2:19. doi:10.1186/2046-7648-2-19")

# Table 1, rapid onset rate (ROR): (lower +Gz bound, n, mean s, SD s, min s).
ROR_BY_GZ = [
    (2.5, 8, 17.13, 7.26, 12.0),
    (4.0, 10, 12.30, 2.95, 6.0),
    (5.0, 8, 11.50, 4.21, 6.0),
    (6.0, 49, 10.61, 4.59, 5.0),
    (7.0, 70, 9.64, 3.29, 5.0),
    (8.0, 97, 9.00, 2.15, 5.0),
    (9.0, 164, 9.20, 2.60, 6.0),
]
# Table 2, ROR by onset rate (G/s): (lower bound, n, mean s, SD s).
ROR_BY_ONSET = [
    (0.2, 16, 15.75, 5.29),   # 0.2 to <0.5
    (0.5, 25, 13.08, 3.37),   # 0.5 to <1
    (1.0, 391, 9.10, 2.40),   # >=1 (no significant trend above 1 G/s)
]
# Table 3, gradual onset rate (GOR, <=0.2 G/s): (lower +Gz bound, n, mean s, SD s).
GOR_BY_GZ = [
    (3.6, 13, 53.00, 9.56),
    (5.0, 40, 57.78, 13.96),
    (6.0, 55, 67.51, 12.31),
    (7.0, 68, 74.51, 11.26),
    (8.0, 98, 85.06, 6.47),
    (9.0, 19, 92.63, 2.79),
]
MIN_LOCINDTI_S = 5.0   # shortest induction time in the dataset (functional buffer period)
LOWEST_ROR_GZ = 2.5    # lowest +Gz level at which the ROR dataset contains a G-LOC
RAPID_ONSET_G_S = 1.0
GRADUAL_ONSET_G_S = 0.2


def _row(table, x):
    row = table[0]
    for r in table:
        if x >= r[0]:
            row = r
    return row


@dataclass(frozen=True)
class VirtualPilot:
    """A virtual F-16 pilot, defined only by published population statistics.

    ``z`` places the pilot's induction times at mean + z*SD of the source tables
    (z = 0: the mean subject who lost consciousness; z < 0: less tolerant). Times
    never go below the 5 s minimum observed in the dataset.
    """

    callsign: str = "VIPER-1"
    z: float = 0.0
    threshold_g: float = LOWEST_ROR_GZ
    recovery_tau_s: float = 10.0   # assumption, not from the source
    caution_at: float = 0.25
    takeover_at: float = 0.5       # 0.5 x 9.65 s (mean at >=7 G) = 4.8 s < 5 s minimum

    def locindti(self, gz: float, onset_g_s: float) -> float:
        """Induction time (s) at sustained ``gz`` reached at mean onset ``onset_g_s``."""
        if gz < self.threshold_g:
            return math.inf
        if onset_g_s <= GRADUAL_ONSET_G_S and gz >= GOR_BY_GZ[0][0]:
            _, _, mean, sd = _row(GOR_BY_GZ, gz)
        else:
            _, _, mean, sd, _ = _row(ROR_BY_GZ, gz)
            if onset_g_s < RAPID_ONSET_G_S:   # transitional band: scale by Table 2
                scale = _row(ROR_BY_ONSET, max(onset_g_s, 0.2))[2] / ROR_BY_ONSET[-1][2]
                mean, sd = mean * scale, sd * scale
        return max(MIN_LOCINDTI_S, mean + self.z * sd)


@dataclass
class ExposureState:
    index: float = 0.0
    above_s: float = 0.0          # continuous time at or above the threshold
    excursion_t0: float | None = None
    excursion_g0: float = 1.0
    onset_g_s: float = 0.0
    level: str = "normal"         # normal | caution | warning | gloc
    gloc: bool = False


class ExposureTracker:
    """Integrates the exposure index sample by sample.

    Onset rate follows the source's definition: the rise from the base +Gz level to
    the current level, divided by the time taken. The base is the lowest +Gz in the
    ``ONSET_WINDOW_S`` before the excursion. The largest onset rate seen in an
    excursion is kept, because faster onset shortens induction time.
    """

    ONSET_WINDOW_S = 10.0

    def __init__(self, pilot: VirtualPilot):
        self.pilot = pilot
        self.s = ExposureState()
        self._hist: deque[tuple[float, float]] = deque()

    def update(self, t: float, gz: float, dt: float) -> ExposureState:
        p, s = self.pilot, self.s
        while self._hist and self._hist[0][0] < t - self.ONSET_WINDOW_S:
            self._hist.popleft()
        if gz >= p.threshold_g:
            if s.excursion_t0 is None:
                t0, g0 = min(self._hist, key=lambda x: x[1]) if self._hist else (t - dt, 1.0)
                s.excursion_t0, s.excursion_g0 = t0, g0
            s.above_s += dt
            elapsed = max(t - s.excursion_t0, dt)
            s.onset_g_s = max(s.onset_g_s, (gz - s.excursion_g0) / elapsed)
            s.index += dt / p.locindti(gz, s.onset_g_s)
        else:
            s.excursion_t0, s.above_s, s.onset_g_s = None, 0.0, 0.0
            s.index *= math.exp(-dt / p.recovery_tau_s)
        self._hist.append((t, gz))
        if s.index >= 1.0:
            s.gloc = True
        s.level = ("gloc" if s.gloc else "warning" if s.index >= p.takeover_at
                   else "caution" if s.index >= p.caution_at else "normal")
        return s


def eye_level_pressure_mmhg(gz: float, map_heart_mmhg: float = 100.0,
                            heart_eye_m: float = 0.30, seat_back_deg: float = 30.0) -> float:
    """Hydrostatic estimate of arterial pressure at eye level.

    Pressure at the heart minus rho*g*h along the seat-back axis. All three inputs
    are assumed textbook-scale values, not measurements; the result is an
    illustration of why vision and consciousness fail as +Gz rises.
    """
    rho_blood, g0, pa_per_mmhg = 1060.0, 9.80665, 133.322
    h = heart_eye_m * math.cos(math.radians(seat_back_deg))
    return map_heart_mmhg - rho_blood * g0 * h * gz / pa_per_mmhg
