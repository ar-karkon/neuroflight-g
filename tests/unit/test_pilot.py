import json
import threading
import urllib.request

import pytest

from neuroflight.pilot import gloc
from neuroflight.pilot.gloc import ExposureTracker, VirtualPilot


def test_locindti_follows_source_tables():
    p = VirtualPilot()
    assert p.locindti(9.5, 3.0) == pytest.approx(9.20)       # Table 1, 9 G row
    assert p.locindti(7.5, 3.0) == pytest.approx(9.64)       # Table 1, 7 to <8
    assert p.locindti(2.0, 3.0) == float("inf")              # below the lowest ROR G-LOC
    assert p.locindti(7.5, 0.1) == pytest.approx(74.51)      # Table 3, gradual onset
    # transitional onset (0.5 to <1 G/s) scales by Table 2: 13.08 / 9.10
    assert p.locindti(8.5, 0.7) == pytest.approx(9.00 * 13.08 / 9.10)
    # never shorter than the 5 s minimum, even for a low-tolerance pilot
    assert VirtualPilot(z=-3).locindti(8.5, 3.0) == gloc.MIN_LOCINDTI_S


def test_takeover_precedes_fastest_observed_gloc():
    """At >=7 G the takeover level is reached before the 5 s minimum induction time."""
    tr, dt, t = ExposureTracker(VirtualPilot()), 0.05, 0.0
    tr.update(t, 1.0, dt)
    t_take = None
    while t < 30:
        t += dt
        s = tr.update(t, 8.0, dt)
        if s.level == "warning" and t_take is None:
            t_take = t
        if s.gloc:
            break
    assert t_take < gloc.MIN_LOCINDTI_S
    assert t == pytest.approx(9.0, abs=0.1)          # mean induction time at 8 G


def test_index_recovers_below_threshold():
    tr = ExposureTracker(VirtualPilot())
    for i in range(60):
        tr.update(i * 0.05, 8.0, 0.05)
    hi = tr.s.index
    for i in range(60, 260):
        tr.update(i * 0.05, 1.0, 0.05)
    assert tr.s.index < hi * 0.4 and tr.s.above_s == 0.0


def test_eye_level_pressure_falls_with_gz():
    assert gloc.eye_level_pressure_mmhg(1.0) > gloc.eye_level_pressure_mmhg(5.0)


@pytest.fixture(scope="module")
def runs():
    from neuroflight.pilot.sim import run
    return {(sc, prot): run(sc, "/tmp/nf_pilot_test", prot)
            for sc in ("rapid_9g_turn", "moderate_turn") for prot in (False, True)}


def test_unprotected_reaches_simulated_gloc(runs):
    s = runs[("rapid_9g_turn", False)]
    assert s["max_gz"] > 7.5 and s["t_gloc_s"] is not None and s["t_takeover_s"] is None


def test_protection_prevents_gloc_and_impact(runs):
    for sc in ("rapid_9g_turn", "moderate_turn"):
        s = runs[(sc, True)]
        assert s["t_takeover_s"] is not None and s["t_gloc_s"] is None
        assert not s["ground_impact"] and s["max_index"] < 1.0


def test_dashboard_streams_samples():
    from neuroflight.pilot.dashboard import serve
    srv = serve("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        assert b"virtual pilot" in urllib.request.urlopen(base + "/").read()
        sc = json.loads(urllib.request.urlopen(base + "/api/scenarios").read())
        assert {s["id"] for s in sc["scenarios"]} >= {"rapid_9g_turn"}
        with urllib.request.urlopen(base + "/api/stream?scenario=moderate_turn&speed=8") as r:
            first = r.readline().decode()
        assert first.startswith("data: ") and "gz" in json.loads(first[6:])
    finally:
        srv.shutdown()


def test_flightgear_stream_and_command():
    import socket
    import xml.etree.ElementTree as ET

    from neuroflight.flight import fgnet
    from neuroflight.pilot.sim import AIRCRAFT_DIR, fgfs_command, simulate

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))
    sock.settimeout(2.0)
    port = sock.getsockname()[1]
    try:
        for s in simulate("rapid_9g_turn", True, fg=("127.0.0.1", port)):
            if s.t_s >= 0.5:
                break
        pkt = fgnet.decode(sock.recv(2048))
    finally:
        sock.close()
    assert abs(pkt["altitude"] / 0.3048 - 15000) < 200
    setfile = AIRCRAFT_DIR / "neuroflight-f16" / "neuroflight-f16-set.xml"
    model = ET.parse(setfile).getroot().find("sim/model/path").text
    assert model == "AI/Aircraft/f16/Models/f-16.xml"
    cmd = fgfs_command(5500)
    assert "--aircraft=neuroflight-f16" in cmd and "--fdm=null" in cmd and "5500" in cmd
