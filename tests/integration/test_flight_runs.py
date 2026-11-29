"""End-to-end runs of the real JSBSim engine."""

import json
import math

import numpy as np
import pandas as pd
import pytest

from neuroflight.core.schema import COLUMN_NAMES
from neuroflight.flight.replay import TelemetryIntegrityError, load_run
from neuroflight.flight.runner import FT_TO_M, KT_TO_FPS, run_scenario
from neuroflight.flight.scenarios import get_approved_scenario

pytestmark = pytest.mark.integration


def short(scenario_id, duration=None):
    sc = get_approved_scenario(scenario_id)
    return sc.model_copy(update={"duration_s": duration}) if duration else sc


def test_level_cruise_is_steady_and_in_si(tmp_path):
    res = run_scenario(short("level_cruise", 10.0), tmp_path, sample_rate_hz=60)
    df, meta = res.telemetry, res.metadata
    assert meta.quality["valid"], meta.quality["reasons"]
    assert len(df) == 601 and meta.n_samples == 601
    assert np.allclose(np.diff(df["t_s"]), 1 / 60, atol=1e-9)

    ic = res.metadata.scenario["initial"]
    # units: requested 5000 ft / 100 KCAS must appear as metres / m/s
    assert df["alt_m"].iloc[0] == pytest.approx(ic["altitude_ft"] * FT_TO_M, abs=0.5)
    assert df["vcas_m_s"].iloc[0] == pytest.approx(
        ic["airspeed_kts"] * KT_TO_FPS * FT_TO_M, abs=0.1
    )
    # steady: ~1 g head-to-foot, negligible drift
    assert df["gz_pilot_g"].between(0.98, 1.02).all()
    assert np.allclose(df["gz_pilot_g"], -df["nz_pilot_g"])
    assert abs(df["alt_m"].iloc[-1] - df["alt_m"].iloc[0]) < 5.0
    assert df["phi_rad"].abs().max() < math.radians(1)


def test_elevator_doublet_response(tmp_path):
    res = run_scenario("elevator_doublet", tmp_path, sample_rate_hz=60)
    df = res.telemetry
    before = df[df.t_s < 5.0]
    during = df[(df.t_s >= 5.0) & (df.t_s < 8.0)]
    # input visible in the recorded command, offset from trim
    trim = before["elevator_cmd"].iloc[-1]
    assert during["elevator_cmd"].min() == pytest.approx(trim - 0.05, abs=1e-9)
    assert during["elevator_cmd"].max() == pytest.approx(trim + 0.05, abs=1e-9)
    # pitch-up (negative elevator) raises Gz; response is gentle
    assert during["gz_pilot_g"].max() > before["gz_pilot_g"].max() + 0.05
    assert res.metadata.quality["envelope"]["gz_pilot_g"]["within"]


def test_aileron_doublet_rolls(tmp_path):
    res = run_scenario("aileron_doublet", tmp_path, sample_rate_hz=60)
    df = res.telemetry
    assert df.loc[df.t_s.between(5, 8), "p_rad_s"].abs().max() > 0.02
    assert res.metadata.quality["valid"]


def test_runs_are_reproducible_and_seed_sensitive(tmp_path):
    sc = short("light_turbulence_cruise", 5.0)
    a = run_scenario(sc, tmp_path, seed=7, run_id="a")
    b = run_scenario(sc, tmp_path, seed=7, run_id="b")
    c = run_scenario(sc, tmp_path, seed=8, run_id="c")
    assert a.metadata.telemetry_sha256 == b.metadata.telemetry_sha256
    assert a.metadata.telemetry_sha256 != c.metadata.telemetry_sha256


def test_write_then_replay_roundtrip(tmp_path):
    res = run_scenario(short("level_cruise", 2.0), tmp_path, sample_rate_hz=30)
    meta, df = load_run(res.run_dir)
    assert meta.run_id == res.metadata.run_id
    assert tuple(df.columns) == COLUMN_NAMES
    assert np.allclose(df.to_numpy(), res.telemetry.to_numpy(), rtol=1e-9, atol=1e-9)
    stored = json.loads((res.run_dir / "metadata.json").read_text())
    assert stored["engine"] == "jsbsim" and stored["random_seed"] == 1


def test_tampered_telemetry_detected(tmp_path):
    res = run_scenario(short("level_cruise", 1.0), tmp_path)
    path = res.run_dir / "telemetry.csv"
    path.write_text(path.read_text().replace("\n", "\n", 1) + "0\n")
    with pytest.raises(TelemetryIntegrityError, match="hash"):
        load_run(res.run_dir)


def test_incompatible_sample_rate_rejected(tmp_path):
    with pytest.raises(ValueError, match="must divide"):
        run_scenario(short("level_cruise", 1.0), tmp_path, sample_rate_hz=7)


def test_flight_run_couples_to_physiology(tmp_path):
    from neuroflight.coupling import flight_physiology as fp

    res = run_scenario(short("elevator_doublet", 12.0), tmp_path, run_id="c")
    out, summary = fp.couple_run(res.run_dir)
    df = pd.read_csv(out / "coupled.csv")
    _, tel = load_run(res.run_dir)
    assert np.array_equal(df.t_s.to_numpy(), tel.t_s.to_numpy())
    assert np.isfinite(df[["hr_pct", "map_pct", "bfv_pct"]].to_numpy()).all()
    assert 0.0 < summary["in_domain_fraction"] < 1.0  # doublet exceeds the tilt rate
