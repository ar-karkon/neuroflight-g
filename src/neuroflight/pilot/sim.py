"""F-16 flight with a virtual pilot, a G-LOC exposure index and automatic recovery.

Everything runs in simulation (JSBSim's bundled ``f16`` model). The pilot's stick
inputs are scripted per scenario. When the exposure index reaches the takeover
level and protection is on, a deterministic recovery controller takes the controls:

1. unload: the stick goes to neutral, which the F-16 flight-control laws treat as a
   ~1 g command; roll inputs stay small until the load is under the pull limit;
2. roll the wings level, taking the shorter direction;
3. once the bank is under 30 deg, raise the flight path to level with a pull kept
   below the pilot's exposure threshold (5 g if ground impact is under 10 s away).

The controller is a few lines of feedback, not a learned or language model: its
response time is one simulation step. If the virtual pilot reaches G-LOC (index 1)
without protection, the stick goes to neutral and the pilot makes no further inputs.
"""

from __future__ import annotations

import csv
import json
import math
import time
from collections.abc import Callable, Iterator
from dataclasses import asdict, dataclass, field
from pathlib import Path

import jsbsim

from neuroflight.biomedical import hemodynamics as hm
from neuroflight.coupling.flight_physiology import DEFAULT_MODEL, GZ_TOLERANCE, load_model
from neuroflight.pilot.gloc import (SOURCE, ExposureTracker, VirtualPilot,
                                    eye_level_pressure_mmhg)

SAMPLE_HZ = 20.0
TAKEOVER_MARGIN_G = 0.2   # recovery pull stays this far below the pilot's threshold
GROUND_THREAT_MAX_G = 5.0
GROUND_THREAT_S = 10.0


@dataclass(frozen=True)
class Scenario:
    id: str
    description: str
    altitude_ft: float
    speed_kt: float
    duration_s: float
    # stick(t) -> (aileron, elevator) in [-1, 1]; elevator < 0 pulls
    stick: Callable[[float], tuple[float, float]] = field(repr=False)
    throttle: float = 1.0


def _roll_then_pull(t_roll: float, t_pull: float, pull: float, hold_s: float,
                    ramp_s: float = 0.0):
    def stick(t):
        ail = 0.6 if t_roll <= t < t_roll + 1.0 else 0.0
        if t < t_pull or t >= t_pull + hold_s:
            return ail, 0.0
        frac = 1.0 if ramp_s <= 0 else min(1.0, (t - t_pull) / ramp_s)
        return ail, pull * frac
    return stick


SCENARIOS = {s.id: s for s in [
    Scenario("rapid_9g_turn", "Rapid-onset maximum-performance turn held for 20 s "
             "(15 000 ft, 500 kt)", 15000, 500, 45, _roll_then_pull(2, 3, -1.0, 20)),
    Scenario("gradual_spiral", "Gradual-onset descending spiral: stick ramped to full "
             "aft over 25 s (25 000 ft, 500 kt)", 25000, 500, 60,
             _roll_then_pull(2, 3, -1.0, 40, ramp_s=25)),
    Scenario("moderate_turn", "Moderate turn, half stick for 25 s (15 000 ft, 450 kt)",
             15000, 450, 45, _roll_then_pull(2, 3, -0.45, 25)),
]}


@dataclass
class Sample:
    t_s: float
    gz: float
    onset_g_s: float
    alt_ft: float
    kcas: float
    pitch_deg: float
    roll_deg: float
    gamma_deg: float
    heading_deg: float
    aileron: float
    elevator: float
    index: float
    above_threshold_s: float
    level: str
    control: str            # pilot | auto_recovery | none (G-LOC, no inputs) | ground_impact
    eye_level_mmhg: float
    hr_pct: float | None    # tilt-model output, only inside its validated domain
    map_pct: float | None
    physiology_in_domain: bool
    ground_threat: bool = False


class _Physiology:
    """Tilt-calibrated population model; reports only inside its validated domain."""

    def __init__(self, dt: float, model_path=DEFAULT_MODEL):
        self.params, art, self.sha = load_model(model_path)
        self.v = art["validity"]
        self.stepper = hm.Stepper(self.params, dt)
        for _ in range(int(900.0 / dt)):   # seated 1 g adaptation, as in the coupler
            out = self.stepper.step(1.0)
        self.ref = out

    def step(self, gz: float) -> tuple[float | None, float | None, bool]:
        hr, mp, _ = self.stepper.step(gz)
        ok = self.v["gz_min_g"] <= gz <= self.v["gz_max_g"] + GZ_TOLERANCE
        if not ok:
            return None, None, False
        return (round(100 * (hr / self.ref[0] - 1), 1), round(100 * (mp / self.ref[1] - 1), 1),
                True)


class Recovery:
    """Deterministic unload / wings-level / level-off controller.

    The pull is closed-loop on load factor. Its limit is just under the virtual pilot's
    exposure threshold, so the index decays during recovery. It is raised
    to ``GROUND_THREAT_MAX_G`` while the projected time to ground impact is below
    ``GROUND_THREAT_S``, because then the ground is the larger risk.
    """

    def __init__(self, dt: float, g_limit: float):
        self.dt, self.elev, self.g_limit = dt, 0.0, g_limit
        self.ground_threat = False

    def command(self, fdm) -> tuple[float, float]:
        phi = fdm["attitude/phi-deg"]
        p = math.degrees(fdm["velocities/p-rad_sec"])
        gamma = fdm["flight-path/gamma-deg"]
        nz = -fdm["accelerations/n-pilot-z-norm"]
        sink = -fdm["velocities/h-dot-fps"]
        agl = fdm["position/h-agl-ft"]
        self.ground_threat = sink > 0 and agl / sink < GROUND_THREAT_S
        diving = gamma < -10.0
        fdm["fcs/throttle-cmd-norm"] = 0.0 if diving else 0.8
        fdm["fcs/speedbrake-cmd-norm"] = 1.0 if diving else 0.0
        ail = max(-1.0, min(1.0, -0.02 * phi - 0.004 * p))
        if abs(phi) > 30:          # unload first, then roll
            self.elev = 0.0
            return (ail if nz < self.g_limit else 0.1 * ail), 0.0
        g_lim = GROUND_THREAT_MAX_G if self.ground_threat else self.g_limit
        g_tgt = max(0.5, min(g_lim, 1.0 + 0.1 * (2.0 - gamma)))
        self.elev = max(-1.0, min(0.3, self.elev - 0.8 * (g_tgt - nz) * self.dt))
        return ail, self.elev


def _make_fdm(sc: Scenario):
    fdm = jsbsim.FGFDMExec(None)
    fdm.set_debug_level(0)
    if not fdm.load_model("f16"):
        raise RuntimeError("JSBSim f16 model not found")
    fdm["ic/h-sl-ft"], fdm["ic/vc-kts"], fdm["ic/psi-true-deg"] = sc.altitude_ft, sc.speed_kt, 0.0
    fdm.run_ic()
    fdm["propulsion/set-running"] = -1
    fdm["fcs/throttle-cmd-norm"] = sc.throttle
    fdm["simulation/do_simple_trim"] = 1
    return fdm


def simulate(scenario: str, protect: bool = True, pilot: VirtualPilot | None = None,
             realtime: bool = False, speed: float = 1.0) -> Iterator[Sample]:
    """Yield one :class:`Sample` per 1/SAMPLE_HZ s of simulated flight."""
    sc = SCENARIOS[scenario]
    pilot = pilot or VirtualPilot()
    fdm = _make_fdm(sc)
    dt = fdm.get_delta_t()
    per = max(1, int(round(1.0 / (SAMPLE_HZ * dt))))
    sdt = per * dt
    track, phys, rec = ExposureTracker(pilot), _Physiology(sdt), Recovery(dt, pilot.threshold_g - TAKEOVER_MARGIN_G)
    control, k, t_wall0 = "pilot", 0, time.perf_counter()
    ail = elev = 0.0
    while True:
        t = fdm["simulation/sim-time-sec"]
        if t >= sc.duration_s:
            return
        impact = fdm["position/h-agl-ft"] <= 0.0
        if k % per == 0:
            gz = -fdm["accelerations/n-pilot-z-norm"]
            st = track.update(t, gz, sdt)
            if control == "pilot" and protect and st.level in ("warning", "gloc"):
                control = "auto_recovery"
            if control == "pilot" and st.gloc:
                control = "none"
            if impact:
                control = "ground_impact"
            hr, mp, ok = phys.step(gz)
            if control == "pilot":
                ail, elev = sc.stick(t)
            elif control != "auto_recovery":
                ail, elev = 0.0, 0.0
            yield Sample(round(t, 3), round(gz, 3), round(st.onset_g_s, 2),
                         round(fdm["position/h-sl-ft"]), round(fdm["velocities/vc-kts"], 1),
                         round(fdm["attitude/theta-deg"], 1), round(fdm["attitude/phi-deg"], 1),
                         round(fdm["flight-path/gamma-deg"], 1),
                         round(fdm["attitude/psi-deg"] % 360, 1), round(ail, 3), round(elev, 3),
                         round(st.index, 3), round(st.above_s, 2), st.level, control,
                         round(eye_level_pressure_mmhg(gz), 1), hr, mp, ok,
                         bool(control == "auto_recovery" and rec.ground_threat))
            if impact:
                return
            if realtime:
                lag = t / speed - (time.perf_counter() - t_wall0)
                if lag > 0:
                    time.sleep(lag)
        if control == "auto_recovery":     # the controller runs at the FDM rate
            ail, elev = rec.command(fdm)
        fdm["fcs/aileron-cmd-norm"], fdm["fcs/elevator-cmd-norm"] = ail, elev
        fdm.run()
        k += 1


def summarise(samples: list[Sample], scenario: str, protect: bool, pilot: VirtualPilot) -> dict:
    first = lambda pred: next((s.t_s for s in samples if pred(s)), None)  # noqa: E731
    return {
        "scenario": scenario, "description": SCENARIOS[scenario].description,
        "protection": protect, "pilot": asdict(pilot), "source": SOURCE,
        "max_gz": max(s.gz for s in samples if s.control != "ground_impact"),
        "max_index": max(s.index for s in samples),
        "t_caution_s": first(lambda s: s.level != "normal"),
        "t_takeover_s": first(lambda s: s.control == "auto_recovery"),
        "t_gloc_s": first(lambda s: s.level == "gloc"),
        "min_alt_ft": min(s.alt_ft for s in samples),
        "ground_impact": samples[-1].control == "ground_impact",
        "t_ground_impact_s": first(lambda s: s.control == "ground_impact"),
        "physiology_in_domain_fraction": round(
            sum(s.physiology_in_domain for s in samples) / len(samples), 3),
        "label": "Simulation with a virtual pilot built from published centrifuge "
                 "statistics. Not a prediction for any real person.",
    }


def run(scenario: str, out_dir: str | Path, protect: bool = True,
        pilot: VirtualPilot | None = None) -> dict:
    pilot = pilot or VirtualPilot()
    samples = list(simulate(scenario, protect, pilot))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tag = f"{scenario}_{'protected' if protect else 'unprotected'}"
    with open(out / f"{tag}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(asdict(samples[0])))
        w.writeheader()
        w.writerows(asdict(s) for s in samples)
    summ = summarise(samples, scenario, protect, pilot)
    (out / f"{tag}.json").write_text(json.dumps(summ, indent=1) + "\n")
    return summ
