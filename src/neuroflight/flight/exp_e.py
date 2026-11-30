"""Experiment E: live loop with a FlightGear display stream (docs/validation.md).

For every approved scenario: a headless run and a live run (wall-clock paced, FGNetFDM
stream to a local UDP receiver, online physiology) with the same seed. Criteria L1–L5
are evaluated automatically; L6 (visual check in FlightGear) is manual.
"""

from __future__ import annotations

import json
import math
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from neuroflight.coupling import flight_physiology as fp
from neuroflight.evaluation_utils import git_commit
from neuroflight.flight import fgnet
from neuroflight.flight.live import run_live
from neuroflight.flight.runner import run_scenario
from neuroflight.flight.scenarios import load_catalog

FG_RATE_HZ = 60.0
CRIT = {"median_lag_s": 0.005, "p99_lag_s": 0.050, "final_drift_s": 0.1,
        "rate_tolerance": 0.02, "physiology_abs_tol": 1e-9}
F32_REL = 2.0 ** -23  # float32 unit round-off


def _no_comparison() -> dict:
    """Result when too few packets arrived to compare; NaN errors make L3 fail."""
    return {"packet_offset": 0, "n_compared": 0, **{k: float("nan") for k in
            ("lat_rad", "lon_rad", "alt_m", "phi_rad", "theta_rad", "psi_rad")}}


def _display_errors(tel: pd.DataFrame, packets: list[tuple[float, dict]]) -> dict:
    """Align packets with telemetry rows by position and report the worst errors."""
    if not packets:
        return _no_comparison()
    pk = pd.DataFrame([p for _, p in packets])
    lat = np.radians(tel.lat_deg.to_numpy())
    lon = np.radians(tel.lon_deg.to_numpy())
    best = None
    for off in range(-2, 3):  # JSBSim may emit before or after the sampled step
        i0, j0 = max(0, off), max(0, -off)
        n = min(len(pk) - i0, len(tel) - j0)
        if n < len(tel) // 2:
            continue
        e = (np.abs(pk.latitude.to_numpy()[i0:i0 + n] - lat[j0:j0 + n]).max()
             + np.abs(pk.longitude.to_numpy()[i0:i0 + n] - lon[j0:j0 + n]).max())
        if best is None or e < best[0]:
            best = (e, i0, j0, n)
    if best is None:  # too few decodable packets: report a failed comparison
        return _no_comparison()
    _, i0, j0, n = best
    p, t = pk.iloc[i0:i0 + n], tel.iloc[j0:j0 + n]
    out = {"packet_offset": int(i0 - j0), "n_compared": int(n)}
    out["lat_rad"] = float(np.abs(p.latitude.to_numpy() - np.radians(t.lat_deg.to_numpy())).max())
    out["lon_rad"] = float(np.abs(p.longitude.to_numpy() - np.radians(t.lon_deg.to_numpy())).max())
    out["alt_m"] = float(np.abs(p.altitude.to_numpy() - t.alt_m.to_numpy()).max())
    for a in ("phi", "theta", "psi"):
        d = p[a].to_numpy() - t[f"{a}_rad"].to_numpy()
        d = (d + math.pi) % (2 * math.pi) - math.pi  # wrap heading
        out[f"{a}_rad"] = float(np.abs(d).max())
    return out


def run(seed: int = 1, model_path=fp.DEFAULT_MODEL, work_dir: str | None = None,
        log=print) -> dict:
    work = Path(work_dir or tempfile.mkdtemp(prefix="exp_e_"))
    params, art, model_sha = fp.load_model(model_path)
    rows = []
    for sid in load_catalog():
        head = run_scenario(sid, work, seed=seed, run_id=f"{sid}-headless")
        with fgnet.Receiver() as rx:
            live, summ = run_live(sid, work, fg_port=rx.port, fg_rate_hz=FG_RATE_HZ, seed=seed,
                                  model_path=model_path, run_id=f"{sid}-live", status=None)
        # the in-memory telemetry is what the stream and the display consumed; the CSV
        # copy is rounded to 10 significant digits (deviation 2 in docs/validation.md)
        tel = live.telemetry
        stream = pd.read_csv(live.run_dir / "live" / "physiology_stream.csv")
        off = fp.couple(tel, params, art["validity"])
        phys = float(np.abs(stream[["hr_pct", "map_pct", "bfv_pct"]].to_numpy()
                            - off[["hr_pct", "map_pct", "bfv_pct"]].to_numpy()).max())
        arrivals = np.array([t for t, _ in rx.packets])
        rate = (len(arrivals) - 1) / (arrivals[-1] - arrivals[0]) if len(arrivals) > 1 else 0.0
        disp = _display_errors(tel, rx.packets)
        versions = {p["version"] for _, p in rx.packets}
        pace = summ["pacing"]
        # float32 fields: tolerance relative to magnitude (angles <= pi)
        f32_tol = 4 * F32_REL * math.pi
        checks = {
            "L1_telemetry_identical": (head.run_dir / "telemetry.csv").read_bytes()
                                      == (live.run_dir / "telemetry.csv").read_bytes(),
            "L2_pacing": (pace["median_lag_s"] <= CRIT["median_lag_s"]
                          and pace["p99_lag_s"] <= CRIT["p99_lag_s"]
                          and abs(pace["final_drift_s"]) <= CRIT["final_drift_s"]),
            "L3_display_stream": (not rx.errors and versions == {fgnet.FG_NET_FDM_VERSION}
                                  and disp["n_compared"] >= len(tel) - 1
                                  and abs(rate / FG_RATE_HZ - 1) <= CRIT["rate_tolerance"]
                                  and disp["lat_rad"] <= 1e-12 and disp["lon_rad"] <= 1e-12
                                  and disp["alt_m"] <= 1e-9
                                  and max(disp["phi_rad"], disp["theta_rad"], disp["psi_rad"])
                                  <= f32_tol),
            "L4_streaming_equals_offline": phys <= CRIT["physiology_abs_tol"],
        }
        row = {"scenario": sid, **checks, "pass": all(checks.values()),
               "median_lag_ms": pace["median_lag_s"] * 1e3, "p99_lag_ms": pace["p99_lag_s"] * 1e3,
               "max_lag_ms": pace["max_lag_s"] * 1e3, "final_drift_ms": pace["final_drift_s"] * 1e3,
               "packets": len(rx.packets), "packet_rate_hz": rate, "decode_errors": len(rx.errors),
               **{f"disp_{k}": v for k, v in disp.items()},
               "physiology_max_abs_diff": phys,
               "L5_in_domain_agreement": float((stream.in_domain == off.in_domain).mean()),
               "L5_strict_agreement": float((stream.in_domain_strict
                                             == off.in_domain_strict).mean()),
               "live_strict_fraction": float(stream.in_domain_strict.mean()),
               "offline_strict_fraction": float(off.in_domain_strict.mean())}
        log(f"{sid}: {'PASS' if row['pass'] else 'FAIL'} "
            + " ".join(f"{k}={v}" for k, v in checks.items()))
        rows.append(row)
    return {"rows": pd.DataFrame(rows), "model_sha256": model_sha, "seed": seed}


def write(res: dict, out_dir: str | Path = "results/experiments/exp_e_live_v1") -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    df = res["rows"]
    df.to_csv(out / "summary.csv", index=False, float_format="%.6g")
    meta = {"experiment": "exp_e_live_v1",
            "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "git_commit": git_commit(), "seed": res["seed"], "model_sha256": res["model_sha256"],
            "criteria": CRIT, "fg_rate_hz": FG_RATE_HZ,
            "L6_visual_check": "not run (FlightGear 2024.1 did not get past its loading screen on the evaluation host; see docs/validation.md)",
            "all_pass": bool(df["pass"].all())}
    (out / "metrics.json").write_text(json.dumps(meta, indent=2) + "\n")
    yn = lambda b: "pass" if b else "**FAIL**"  # noqa: E731
    lines = ["# Experiment E — live loop with FlightGear display stream (`exp_e_live_v1`)", "",
             f"Commit `{(meta['git_commit'] or 'unknown')[:10]}`, seed {res['seed']}. Criteria are "
             "pre-registered in `docs/validation.md`.", "",
             "| Scenario | L1 telemetry identical | L2 pacing | L3 display stream | "
             "L4 streaming = offline | Overall |", "| --- | --- | --- | --- | --- | --- |"]
    for _, r in df.iterrows():
        lines.append(f"| {r.scenario} | {yn(r.L1_telemetry_identical)} | {yn(r.L2_pacing)} | "
                     f"{yn(r.L3_display_stream)} | {yn(r.L4_streaming_equals_offline)} | "
                     f"{yn(r['pass'])} |")
    lines += ["", "## Measurements", "",
              "| Scenario | Median lag [ms] | p99 lag [ms] | Max lag [ms] | Final drift [ms] | "
              "Packets | Rate [Hz] | Max attitude error [rad] | Max physiology diff [%-pt] |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for _, r in df.iterrows():
        att = max(r.disp_phi_rad, r.disp_theta_rad, r.disp_psi_rad)
        lines.append(f"| {r.scenario} | {r.median_lag_ms:.2f} | {r.p99_lag_ms:.2f} | "
                     f"{r.max_lag_ms:.2f} | {r.final_drift_ms:.2f} | {r.packets} | "
                     f"{r.packet_rate_hz:.2f} | {att:.2e} | {r.physiology_max_abs_diff:.1e} |")
    lines += ["", "## L5 — causal live labels vs centred offline labels (reported)", "",
              "| Scenario | `in_domain` agreement | `in_domain_strict` agreement | "
              "Strict fraction live | Strict fraction offline |", "| --- | --- | --- | --- | --- |"]
    for _, r in df.iterrows():
        lines.append(f"| {r.scenario} | {r.L5_in_domain_agreement:.1%} | "
                     f"{r.L5_strict_agreement:.1%} | {r.live_strict_fraction:.1%} | "
                     f"{r.offline_strict_fraction:.1%} |")
    lines += ["", f"L6 (visual check in FlightGear): {meta['L6_visual_check']}.", ""]
    (out / "report.md").write_text("\n".join(lines))
    return [out / "summary.csv", out / "metrics.json", out / "report.md"]
