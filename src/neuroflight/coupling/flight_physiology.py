"""Offline coupling of flight telemetry to the reduced-order physiology model.

The head-to-foot load factor at the modelled pilot eye point (``gz_pilot_g``)
drives the tilt-calibrated model (``configs/models/tilt_physical_v1.json``).
Outputs are % changes of HR, MAP and MCA BFV relative to the adapted state at
the first telemetry sample (a seated occupant at about 1 g).

Every output sample carries a validity label. The model was fitted to 80 deg
head-up tilt in older adults: inputs between 0 and 0.985 g, reached over the
fitted table-transit ramp, for up to 240 s. Samples whose input level or rate
of change lies outside that envelope are marked ``in_domain = False`` with a
reason; they are exploratory model extrapolations, not physiological
predictions. Nothing here is a fitness-to-fly or G-tolerance assessment.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from neuroflight import __version__
from neuroflight.biomedical import hemodynamics as hm
from neuroflight.flight.replay import load_run

DEFAULT_MODEL = Path("configs/models/tilt_physical_v1.json")
COUPLING_SCHEMA_VERSION = "1.0.0"
GZ_TOLERANCE = 0.05  # g above the trained maximum still treated as in-domain (1 g seated)
RATE_WINDOW_S = 1.0
HISTORY_TAUS = 3.0  # an out-of-domain input affects outputs for ~3 of the slowest time constants


def export_model_artifact(metrics_json: str | Path, out: str | Path = DEFAULT_MODEL) -> Path:
    """Freeze the physical parameters fitted on all controls in experiment A."""
    meta = json.loads(Path(metrics_json).read_text())
    p = hm.Params(**meta["physical_params_all_controls"])
    gz_max = float(np.sin(np.radians(80.0)))
    art = {
        "model": "tilt_physical_v1",
        "description": "Reduced-order cardiovascular/cerebral model fitted to the mean 80 deg "
                       "head-up-tilt response of 16 control subjects (age 55-75).",
        "source_experiment": meta["experiment"],
        "source_commit": meta["git_commit"],
        "params": p.as_dict(),
        "validity": {
            "gz_min_g": 0.0,
            "gz_max_g": gz_max,
            "max_rate_g_per_s": gz_max / p.ramp_s,
            "horizon_s": 240.0,
            "population": "older adults 55-75 y, controls, supine-to-80-deg tilt, 1 g",
        },
        "outputs": {"hr_pct": "heart rate", "map_pct": "finger mean arterial pressure",
                    "bfv_pct": "mean MCA blood-flow velocity"},
    }
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(art, indent=2) + "\n", encoding="utf-8")
    return out


def load_model(path: str | Path = DEFAULT_MODEL) -> tuple[hm.Params, dict, str]:
    raw = Path(path).read_bytes()
    art = json.loads(raw)
    return hm.Params(**art["params"]), art, hashlib.sha256(raw).hexdigest()


def domain_flags(t: np.ndarray, gz: np.ndarray, validity: dict) -> tuple[np.ndarray, list[str]]:
    lo, hi = validity["gz_min_g"], validity["gz_max_g"] + GZ_TOLERANCE
    dt = float(np.median(np.diff(t)))
    n = max(1, int(round(RATE_WINDOW_S / dt)))
    smooth = pd.Series(gz).rolling(n, center=True, min_periods=1).mean().to_numpy()
    rate = np.abs(np.gradient(smooth, t))
    ok, reasons = np.ones(len(t), bool), []
    for i in range(len(t)):
        r = []
        if not lo <= gz[i] <= hi:
            r.append("gz_level")
        if rate[i] > validity["max_rate_g_per_s"]:
            r.append("gz_rate")
        if t[i] - t[0] > validity["horizon_s"]:
            r.append("horizon")
        ok[i] = not r
        reasons.append(",".join(r))
    return ok, reasons


def history_window_s(params: hm.Params) -> float:
    return HISTORY_TAUS * max(params.tau_v, params.tau_h, params.tau_r, params.tau_a, params.tau_q)


def ood_history(t: np.ndarray, in_domain: np.ndarray, window_s: float) -> np.ndarray:
    """True where any out-of-domain input occurred within the last ``window_s``."""
    out = np.zeros(len(t), bool)
    last_bad = -np.inf
    for i in range(len(t)):
        if not in_domain[i]:
            last_bad = t[i]
        out[i] = t[i] - last_bad <= window_s
    return out


def couple(telemetry: pd.DataFrame, params: hm.Params, validity: dict) -> pd.DataFrame:
    """``in_domain`` labels the *input* sample; ``in_domain_strict`` additionally
    requires that no out-of-domain input occurred within the model's memory
    (3 x its slowest time constant), because the states carry that history."""
    t = telemetry["t_s"].to_numpy(float)
    gz = telemetry["gz_pilot_g"].to_numpy(float)
    y = hm.simulate_series(params, t, gz)
    ok, reasons = domain_flags(t, gz, validity)
    strict = ok & ~ood_history(t, ok, history_window_s(params))
    return pd.DataFrame({
        "t_s": t, "gz_pilot_g": gz,
        "hr_pct": y[0], "map_pct": y[1], "bfv_pct": y[2],
        "in_domain": ok, "in_domain_strict": strict, "out_of_domain_reason": reasons,
    })


def couple_run(run_dir: str | Path, model_path: str | Path = DEFAULT_MODEL,
               out_name: str = "physiology") -> tuple[Path, dict]:
    """Couple a recorded flight run; writes <run_dir>/<out_name>/coupled.csv + metadata.json."""
    meta_run, df = load_run(run_dir)
    params, art, model_sha = load_model(model_path)
    out_df = couple(df, params, art["validity"])
    out = Path(run_dir) / out_name
    out.mkdir(exist_ok=True)
    # same precision as telemetry.csv so time stamps round-trip exactly
    csv = out_df.to_csv(index=False, float_format="%.10g", lineterminator="\n").encode()
    (out / "coupled.csv").write_bytes(csv)
    summary = {
        "schema_version": COUPLING_SCHEMA_VERSION,
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "neuroflight_version": __version__,
        "flight_run_id": meta_run.run_id,
        "flight_scenario": meta_run.scenario_id,
        "flight_telemetry_sha256": meta_run.telemetry_sha256,
        "model": art["model"],
        "model_sha256": model_sha,
        "coupled_sha256": hashlib.sha256(csv).hexdigest(),
        "n_samples": int(len(out_df)),
        "in_domain_fraction": float(out_df.in_domain.mean()),
        "in_domain_strict_fraction": float(out_df.in_domain_strict.mean()),
        "history_window_s": history_window_s(params),
        "out_of_domain_reasons": {
            k: int(v) for k, v in out_df.out_of_domain_reason[~out_df.in_domain]
            .str.split(",").explode().value_counts().items()
        },
        "ranges": {c: [float(out_df[c].min()), float(out_df[c].max())]
                   for c in ("gz_pilot_g", "hr_pct", "map_pct", "bfv_pct")},
        "validity_note": "Exploratory model output; tilt-calibrated, 1 g, older adults. "
                         "Not a physiological measurement or prediction for any person.",
    }
    (out / "metadata.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return out, summary
