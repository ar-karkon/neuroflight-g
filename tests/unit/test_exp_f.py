import math

import numpy as np
import pytest

from neuroflight.pilot import design, envelope


def test_cases_are_reproducible_and_in_range():
    a, b = envelope.sample_cases(50), envelope.sample_cases(50)
    assert a == b
    for c in a:
        assert 8000 <= c.alt_ft <= 30000 and 350 <= c.kcas <= 550
        assert 60 <= c.bank_deg <= 135 and 0.4 <= c.pull <= 1.0
        assert 0 <= c.ramp_s <= 20 and 15 <= c.hold_s <= 40 and abs(c.z) <= 2.5


def test_absincap_follows_2014_table2():
    assert envelope.absincap_s(0.3, 0.0) == pytest.approx(13.62)
    assert envelope.absincap_s(0.7, 0.0) == pytest.approx(11.26)
    assert envelope.absincap_s(1.2, 0.0) == pytest.approx(8.60)
    assert envelope.absincap_s(3.0, 1.0) == pytest.approx(7.70 + 3.39)
    assert envelope.absincap_s(3.0, -5.0) == 1.0


def test_pilot_stick_rolls_then_pulls_then_releases():
    c = envelope.Case(0, 15000, 450, 90, 0.8, 10, 20, 0.0, 0.0)
    ail, elev = envelope.pilot_stick(c, 1.0, 0.0)
    assert ail > 0 and elev == 0
    assert envelope.pilot_stick(c, envelope.T_PULL + 5, 90)[1] == pytest.approx(-0.4)
    assert envelope.pilot_stick(c, envelope.T_PULL + 15, 90)[1] == pytest.approx(-0.8)
    assert envelope.pilot_stick(c, envelope.T_PULL + 21, 90) == (0.0, 0.0)


def test_statistics_helpers():
    lo, hi = envelope.wilson(90, 100)
    assert 0.82 < lo < 0.84 and 0.94 < hi < 0.96
    assert envelope.mcnemar_exact(0, 0) == 1.0
    assert envelope.mcnemar_exact(8, 0) == pytest.approx(2 * 0.5 ** 8)


def test_margins_of_known_loop():
    # L = wc/s * e^{-d s}: PM = 90 - wc*d (deg), GM = pi/(2 d wc)
    wc, d = 2.0, 0.1
    m = design._margins(lambda s: wc / s * np.exp(-d * s))
    assert m["pm_deg"] == pytest.approx(90 - math.degrees(wc * d), abs=0.3)
    assert m["gm_db"] == pytest.approx(20 * math.log10(math.pi / (2 * d * wc)), abs=0.1)


def test_fopdt_fit_recovers_parameters():
    t = np.linspace(-1, 6, 841)
    y = -0.2 * design._fopdt(t, -8.0, 0.3, 0.05)
    p = design.fit_fopdt(t, y, -0.2)
    assert p["K"] == pytest.approx(-8.0, rel=1e-3) and p["tau"] == pytest.approx(0.3, rel=1e-2)
    assert p["r2"] > 0.999
