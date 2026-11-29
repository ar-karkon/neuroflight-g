"""Run an approved scenario in JSBSim and record versioned telemetry.

Output layout (one directory per run)::

    <out_dir>/<run_id>/
        telemetry.csv   # columns from neuroflight.core.schema, SI units
        metadata.json   # RunMetadata: provenance, hash, quality report

The engine is headless; FlightGear is never a source of physical state. A live
run (``neuroflight.flight.live``) uses the same loop, paced to wall-clock time, and
may stream JSBSim's FGNetFDM packets to FlightGear for display only.
"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import jsbsim
import numpy as np
import pandas as pd

from neuroflight import __version__
from neuroflight.core.schema import COLUMN_NAMES, TELEMETRY_COLUMNS, RunMetadata
from neuroflight.flight.scenarios import Scenario, get_approved_scenario

FT_TO_M = 0.3048
KT_TO_FPS = 1.6878098571011957

# Turbulence magnitudes mapped to JSBSim MIL-spec settings.
_TURB_SEVERITY = {"none": 0, "light": 1}

# Soft envelope used only to flag a run in its quality report.
_ENVELOPE = {
    "vcas_m_s": (60 * KT_TO_FPS * FT_TO_M, 140 * KT_TO_FPS * FT_TO_M),
    "phi_rad": (-math.radians(45), math.radians(45)),
    "gz_pilot_g": (0.5, 1.8),
}

_SURFACE_PROPS = {
    "aileron": "fcs/aileron-cmd-norm",
    "elevator": "fcs/elevator-cmd-norm",
    "rudder": "fcs/rudder-cmd-norm",
}


@dataclass(frozen=True)
class RunResult:
    run_dir: Path
    metadata: RunMetadata
    telemetry: pd.DataFrame


def _git_commit() -> str | None:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=Path(__file__).resolve().parent,
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        )
        return out.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def _make_fdm(scenario: Scenario, seed: int,
              output_directive: str | Path | None = None) -> jsbsim.FGFDMExec:
    fdm = jsbsim.FGFDMExec(None)
    fdm.set_debug_level(0)
    if not fdm.load_model(scenario.aircraft):
        raise RuntimeError(f"JSBSim could not load aircraft {scenario.aircraft!r}")
    fdm["simulation/randomseed"] = seed
    if output_directive is not None:
        # must be registered before run_ic, or JSBSim never opens the output
        if not fdm.set_output_directive(str(output_directive)):
            raise RuntimeError(f"JSBSim rejected output directive {output_directive}")
        # No frames before the loop: run_ic would emit an untrimmed pose. run_scenario
        # enables output at step 1 so each packet carries the state of a recorded sample.
        fdm.disable_output()

    ic = scenario.initial
    # Order matters: JSBSim keeps true airspeed fixed when position/altitude
    # change, which silently alters calibrated airspeed. Set airspeed last.
    fdm["ic/lat-geod-deg"] = ic.latitude_deg
    fdm["ic/long-gc-deg"] = ic.longitude_deg
    fdm["ic/h-sl-ft"] = ic.altitude_ft
    fdm["ic/psi-true-deg"] = ic.heading_deg
    fdm["ic/gamma-deg"] = 0.0
    fdm["ic/vc-kts"] = ic.airspeed_kts
    if not math.isclose(fdm["ic/vc-kts"], ic.airspeed_kts, abs_tol=0.05):
        raise RuntimeError("initial airspeed was not applied as requested")
    if not fdm.run_ic():
        raise RuntimeError("JSBSim failed to apply initial conditions")

    fdm["propulsion/set-running"] = -1
    fdm["fcs/mixture-cmd-norm"] = 0.87
    fdm["fcs/throttle-cmd-norm[0]"] = ic.throttle
    fdm["simulation/do_simple_trim"] = 1  # raises on trim failure

    turb = scenario.turbulence
    if turb.severity != "none":
        fdm["atmosphere/turb-type"] = 3  # MIL-spec (Dryden-like) turbulence
        fdm["atmosphere/turbulence/milspec/windspeed_at_20ft_AGL-fps"] = (
            turb.windspeed_20ft_kts * KT_TO_FPS
        )
        fdm["atmosphere/turbulence/milspec/severity"] = _TURB_SEVERITY[turb.severity]
    return fdm


def _sample(fdm: jsbsim.FGFDMExec, t: float) -> list[float]:
    nz = fdm["accelerations/n-pilot-z-norm"]
    return [
        t,
        fdm["position/lat-geod-deg"],
        fdm["position/long-gc-deg"],
        fdm["position/h-sl-ft"] * FT_TO_M,
        fdm["attitude/phi-rad"],
        fdm["attitude/theta-rad"],
        fdm["attitude/psi-rad"],
        fdm["velocities/p-rad_sec"],
        fdm["velocities/q-rad_sec"],
        fdm["velocities/r-rad_sec"],
        fdm["velocities/vc-fps"] * FT_TO_M,
        fdm["velocities/vtrue-fps"] * FT_TO_M,
        fdm["aero/alpha-rad"],
        fdm["aero/beta-rad"],
        fdm["accelerations/n-pilot-x-norm"],
        fdm["accelerations/n-pilot-y-norm"],
        nz,
        -nz,
        fdm["fcs/aileron-cmd-norm"],
        fdm["fcs/elevator-cmd-norm"],
        fdm["fcs/rudder-cmd-norm"],
        fdm["fcs/throttle-cmd-norm[0]"],
    ]


def quality_report(df: pd.DataFrame, expected_n: int, sample_rate_hz: float) -> dict:
    reasons: list[str] = []
    values = df.to_numpy(dtype=float)
    finite = bool(np.isfinite(values).all())
    if not finite:
        reasons.append("non-finite values present")
    if len(df) != expected_n:
        reasons.append(f"expected {expected_n} samples, got {len(df)}")
    dt = np.diff(df["t_s"].to_numpy())
    uniform = bool(len(dt) == 0 or np.allclose(dt, 1.0 / sample_rate_hz, rtol=0, atol=1e-6))
    if not uniform:
        reasons.append("non-uniform or non-monotonic time base")

    envelope: dict[str, dict] = {}
    for col, (lo, hi) in _ENVELOPE.items():
        cmin, cmax = float(df[col].min()), float(df[col].max())
        ok = lo <= cmin and cmax <= hi
        envelope[col] = {"min": cmin, "max": cmax, "limits": [lo, hi], "within": ok}
        if not ok:
            reasons.append(f"{col} left the soft civil envelope")
    return {
        "valid": not reasons,
        "reasons": reasons,
        "all_finite": finite,
        "uniform_time_base": uniform,
        "envelope": envelope,
    }


def run_scenario(
    scenario: Scenario | str,
    out_dir: str | Path,
    *,
    sample_rate_hz: float = 60.0,
    seed: int = 1,
    run_id: str | None = None,
    realtime: bool = False,
    output_directive: str | Path | None = None,
    on_sample: Callable[[list[float]], None] | None = None,
    timing: list[tuple[float, float]] | None = None,
) -> RunResult:
    """Run one scenario headlessly and write telemetry + metadata.

    Passing a string looks the scenario up in the approved catalog. Passing a
    ``Scenario`` object is allowed for tests; it has been validated against
    the same hard limits on construction.

    Live options (physics is unaffected by any of them):
    ``realtime`` paces each engine step to wall-clock time; ``output_directive``
    registers a JSBSim output (e.g. the FGNetFDM UDP stream to FlightGear);
    ``on_sample`` receives every recorded telemetry row as it is produced; and
    ``timing`` collects ``(sim_t, wall_lag_s)`` pairs at every sample.
    """
    if isinstance(scenario, str):
        scenario = get_approved_scenario(scenario)

    fdm = _make_fdm(scenario, seed, output_directive)
    dt = fdm.get_delta_t()
    steps_per_sample = round(1.0 / (dt * sample_rate_hz))
    if steps_per_sample < 1 or not math.isclose(
        steps_per_sample * dt * sample_rate_hz, 1.0, abs_tol=1e-9
    ):
        raise ValueError(
            f"sample rate {sample_rate_hz} Hz must divide the engine rate {1 / dt:.3f} Hz"
        )

    trim = {ch: fdm[prop] for ch, prop in _SURFACE_PROPS.items()}
    trim_throttle = fdm["fcs/throttle-cmd-norm[0]"]
    n_steps = round(scenario.duration_s / dt)

    rows: list[list[float]] = []
    wall0 = time.perf_counter()
    for step in range(n_steps + 1):
        t = step * dt
        if output_directive is not None and step == 1:
            # the output counter starts here, so packet k holds the state of sample k + 1
            fdm.enable_output()
        if realtime:
            delay = wall0 + t - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
        # Command for the interval [t, t + dt): trim plus any active pulse.
        cmd = dict(trim)
        throttle = trim_throttle
        for ev in scenario.events:
            if ev.t_start_s <= t + 1e-12 < ev.t_end_s:
                if ev.channel == "throttle":
                    throttle = ev.value
                else:
                    cmd[ev.channel] = trim[ev.channel] + ev.value
        for ch, prop in _SURFACE_PROPS.items():
            fdm[prop] = cmd[ch]
        fdm["fcs/throttle-cmd-norm[0]"] = throttle

        if step % steps_per_sample == 0:
            row = _sample(fdm, round(t, 9))
            rows.append(row)
            if timing is not None:
                timing.append((t, time.perf_counter() - wall0 - t))
            if on_sample is not None:
                on_sample(row)
        if step < n_steps and not fdm.run():
            raise RuntimeError(f"JSBSim stopped unexpectedly at t={t:.3f}s")

    df = pd.DataFrame(rows, columns=list(COLUMN_NAMES))
    expected_n = n_steps // steps_per_sample + 1
    quality = quality_report(df, expected_n, sample_rate_hz)

    created = datetime.now(timezone.utc)
    run_id = run_id or f"{scenario.id}-s{seed}-{created:%Y%m%dT%H%M%S%fZ}"
    run_dir = Path(out_dir) / run_id
    run_dir.mkdir(parents=True, exist_ok=False)

    csv_bytes = df.to_csv(index=False, float_format="%.10g", lineterminator="\n").encode()
    (run_dir / "telemetry.csv").write_bytes(csv_bytes)

    meta = RunMetadata(
        run_id=run_id,
        created_utc=created,
        scenario_id=scenario.id,
        scenario=scenario.model_dump(mode="json"),
        aircraft=scenario.aircraft,
        engine_version=jsbsim.__version__,
        neuroflight_version=__version__,
        git_commit=_git_commit(),
        integration_dt_s=dt,
        sample_rate_hz=sample_rate_hz,
        n_samples=len(df),
        random_seed=seed,
        columns=list(TELEMETRY_COLUMNS),
        telemetry_sha256=hashlib.sha256(csv_bytes).hexdigest(),
        quality=quality,
    )
    (run_dir / "metadata.json").write_text(
        json.dumps(meta.model_dump(mode="json"), indent=2) + "\n", encoding="utf-8"
    )
    return RunResult(run_dir=run_dir, metadata=meta, telemetry=df)
