"""Live run: an approved scenario paced to wall-clock time, streamed to FlightGear
for display, with physiology computed online.

    neuroflight-fly live elevator_doublet --fg-port 5500
    fgfs --fdm=null --native-fdm=socket,in,60,,5500,udp --aircraft=c172p ...

JSBSim is the only source of physical state; FlightGear receives the FGNetFDM stream
and is never read back. Control inputs come only from the approved scenario. The
recorded telemetry is the same as a headless run of the same scenario and seed
(experiment E, L1).

Outputs, next to the usual ``telemetry.csv`` / ``metadata.json``::

    <run_dir>/live/physiology_stream.csv   # rows as emitted online, causal labels
    <run_dir>/live/timing.csv              # sim time and wall-clock lag per sample
    <run_dir>/live/live.json               # pacing statistics and stream settings
"""

from __future__ import annotations

import json
import tempfile
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from neuroflight.core.schema import COLUMN_NAMES
from neuroflight.coupling.flight_physiology import DEFAULT_MODEL, load_model
from neuroflight.coupling.streaming import StreamingCoupler
from neuroflight.flight import fgnet
from neuroflight.flight.runner import RunResult, run_scenario
from neuroflight.flight.scenarios import get_approved_scenario

_GZ = COLUMN_NAMES.index("gz_pilot_g")
_T = COLUMN_NAMES.index("t_s")


def fgfs_command(port: int, rate_hz: float, aircraft: str = "c172p") -> str:
    return (f"fgfs --fdm=null --native-fdm=socket,in,{rate_hz:g},,{port},udp "
            f"--aircraft={aircraft} --disable-ai-traffic --disable-real-weather-fetch --disable-terrasync --disable-splash-screen --disable-clouds --fog-fastest --geometry=1024x768")


def pacing_stats(timing: list[tuple[float, float]]) -> dict:
    lag = np.array([x[1] for x in timing])
    return {"n": int(lag.size), "median_lag_s": float(np.median(lag)),
            "p99_lag_s": float(np.percentile(lag, 99)), "max_lag_s": float(lag.max()),
            "final_drift_s": float(lag[-1])}


def run_live(scenario: str, out_dir: str | Path, *, fg_host: str | None = "127.0.0.1",
             fg_port: int = 5500, fg_rate_hz: float = 60.0, seed: int = 1,
             model_path: str | Path = DEFAULT_MODEL, run_id: str | None = None,
             status: Callable[[str], None] | None = print,
             status_every_s: float = 1.0) -> tuple[RunResult, dict]:
    sc = get_approved_scenario(scenario)
    params, art, model_sha = load_model(model_path)
    sample_rate = 60.0
    coupler = StreamingCoupler(params, art["validity"], 1.0 / sample_rate)
    emitted: list = []
    timing: list[tuple[float, float]] = []
    next_status = [0.0]

    def on_sample(row: list[float]) -> None:
        t = row[_T]
        emitted.extend(coupler.push(t, row[_GZ]))
        if status is not None and t >= next_status[0] and emitted:
            r = emitted[-1]
            lag = timing[-1][1] * 1e3 if timing else float("nan")
            tag = "in-domain" if r.in_domain_strict else (
                "in-domain(input)" if r.in_domain else f"OUT:{r.out_of_domain_reason}")
            status(f"t={t:6.1f}s  gz={row[_GZ]:5.3f}  HR {r.hr_pct:+6.2f}%  "
                   f"MAP {r.map_pct:+6.2f}%  BFV {r.bfv_pct:+6.2f}%  [{tag}]  lag {lag:5.1f} ms")
            next_status[0] += status_every_s

    with tempfile.TemporaryDirectory() as tmp:
        directive = None
        if fg_host:
            directive = Path(tmp) / "fg_output.xml"
            directive.write_text(fgnet.output_directive_xml(fg_host, fg_port, fg_rate_hz))
        res = run_scenario(sc, out_dir, sample_rate_hz=sample_rate, seed=seed, run_id=run_id,
                           realtime=True, output_directive=directive, on_sample=on_sample,
                           timing=timing)
    emitted.extend(coupler.finish())

    live = res.run_dir / "live"
    live.mkdir()
    pd.DataFrame([asdict(r) for r in emitted]).to_csv(
        live / "physiology_stream.csv", index=False, float_format="%.10g", lineterminator="\n")
    pd.DataFrame(timing, columns=["t_s", "wall_lag_s"]).to_csv(
        live / "timing.csv", index=False, float_format="%.6g", lineterminator="\n")
    summary = {
        "scenario": sc.id, "seed": seed, "run_id": res.metadata.run_id,
        "telemetry_sha256": res.metadata.telemetry_sha256,
        "display_stream": ({"protocol": "FGNetFDM", "version": fgnet.FG_NET_FDM_VERSION,
                            "host": fg_host, "port": fg_port, "rate_hz": fg_rate_hz,
                            "fgfs": fgfs_command(fg_port, fg_rate_hz, sc.aircraft)}
                           if fg_host else None),
        "model": art["model"], "model_sha256": model_sha,
        "pacing": pacing_stats(timing),
        "labels": {"causal": True,
                   "in_domain_fraction": float(np.mean([r.in_domain for r in emitted])),
                   "in_domain_strict_fraction": float(np.mean([r.in_domain_strict
                                                               for r in emitted]))},
        "note": "FlightGear is a display only; physics, inputs and physiology come from "
                "JSBSim, the approved scenario and the frozen model. Exploratory output.",
    }
    (live / "live.json").write_text(json.dumps(summary, indent=2) + "\n")
    return res, summary
