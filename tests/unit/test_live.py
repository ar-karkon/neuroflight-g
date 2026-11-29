import struct
import tempfile
from pathlib import Path

import numpy as np
import pytest

from neuroflight.biomedical import hemodynamics as hm
from neuroflight.coupling.flight_physiology import couple, load_model
from neuroflight.coupling.streaming import StreamingCoupler
from neuroflight.flight import fgnet
from neuroflight.flight.runner import run_scenario


def test_fgnet_decode_roundtrip_and_validation():
    vals = [0] * len(struct.unpack(fgnet._FMT, b"\0" * fgnet.PACKET_SIZE))
    vals[0], vals[2], vals[3], vals[4], vals[6] = 24, 0.1, 0.7, 1234.5, 0.25
    pkt = struct.pack(fgnet._FMT, *vals)
    d = fgnet.decode(pkt)
    assert fgnet.PACKET_SIZE == 408
    assert (d["longitude"], d["latitude"], d["altitude"]) == (0.1, 0.7, 1234.5)
    assert d["phi"] == pytest.approx(0.25) and len(d["rpm"]) == 4
    with pytest.raises(ValueError):
        fgnet.decode(pkt[:-1])
    vals[0] = 23
    with pytest.raises(ValueError, match="version"):
        fgnet.decode(struct.pack(fgnet._FMT, *vals))


def test_stepper_matches_integrate_bit_for_bit():
    p = hm.Params()
    gz = np.random.default_rng(1).uniform(0, 1.2, 3000)
    st = hm.Stepper(p, 0.05)
    assert np.array_equal(hm.integrate(p, gz, 0.05), np.array([st.step(g) for g in gz]).T)


@pytest.fixture(scope="module")
def doublet_runs():
    d = Path(tempfile.mkdtemp())
    with fgnet.Receiver() as rx:
        x = d / "fg.xml"
        x.write_text(fgnet.output_directive_xml("127.0.0.1", rx.port, 60))
        streamed = run_scenario("elevator_doublet", d, run_id="streamed", output_directive=x)
    plain = run_scenario("elevator_doublet", d, run_id="plain")
    return plain, streamed, rx.packets


def test_display_stream_does_not_change_physics(doublet_runs):
    plain, streamed, _ = doublet_runs
    assert plain.metadata.telemetry_sha256 == streamed.metadata.telemetry_sha256


def test_display_packets_carry_recorded_samples(doublet_runs):
    _, streamed, packets = doublet_runs
    tel = streamed.telemetry
    assert len(packets) == len(tel) - 1  # packet k = sample k + 1; nothing pre-trim
    th = np.array([p["theta"] for _, p in packets])
    lat = np.array([p["latitude"] for _, p in packets])
    assert np.abs(th - tel.theta_rad.to_numpy()[1:]).max() < 1e-6       # float32
    assert np.abs(lat - np.radians(tel.lat_deg.to_numpy()[1:])).max() < 1e-12


def test_streaming_coupler_equals_offline(doublet_runs):
    plain, _, _ = doublet_runs
    params, art, _ = load_model()
    tel = plain.telemetry
    sc = StreamingCoupler(params, art["validity"], 1 / 60)
    rows = []
    for t, g in zip(tel.t_s, tel.gz_pilot_g):
        rows += sc.push(float(t), float(g))
        assert all(r.t_s <= t for r in rows)  # never emits a sample before it arrives
    rows += sc.finish()
    off = couple(tel, params, art["validity"])
    on = np.array([[r.hr_pct, r.map_pct, r.bfv_pct] for r in rows])
    assert len(rows) == len(off)
    assert np.abs(on - off[["hr_pct", "map_pct", "bfv_pct"]].to_numpy()).max() <= 1e-12
