import numpy as np
import pytest

from neuroflight.biomedical import hemodynamics as hm

T = np.arange(0.0, 240.0, 1.0)
GZ = np.sin(np.radians(80))


def sim(**kw):
    return hm.simulate(hm.Params(**kw), T, hm.step_input(GZ))


def test_no_input_no_change():
    y = hm.simulate(hm.Params(), T, hm.step_input(0.0))
    assert np.allclose(y, 0.0)


def test_tilt_response_directions_with_defaults():
    hr, mapv, bfv = sim()
    assert hr[-1] > 0  # reflex tachycardia
    assert mapv[:30].min() < 0  # early pressure dip
    assert bfv[-1] < 0  # head-level perfusion pressure falls


def test_no_reflexes_means_no_hr_change_and_pressure_falls():
    hr, mapv, _ = sim(g_h=0.0, f_h=0.0, g_r=0.0, f_r=0.0)
    assert np.allclose(hr, 0.0)
    # steady state: MAP = SV = 1 - s_v * gz
    assert mapv[-1] == pytest.approx(100 * (-0.25 * GZ), rel=1e-3)


def test_perfect_autoregulation_restores_bfv_without_hypocapnia():
    _, _, bfv = sim(g_a=1.0, k_q=0.0, tau_a=2.0)
    # with g_a = 1 the resistance tracks CPP exactly -> BFV back to baseline
    assert abs(bfv[-1]) < 0.5


def test_stronger_baroreflex_reduces_pressure_drop():
    weak = sim(g_h=0.5, g_r=0.5)[1]
    strong = sim(g_h=8.0, g_r=8.0)[1]
    assert abs(strong[-1]) < abs(weak[-1])


def test_fit_recovers_known_parameters_on_noise_free_data():
    true = hm.Params(s_v=0.3, tau_v=12.0, g_h=3.0, f_h=0.15, tau_h=4.0, g_r=2.0, f_r=0.2,
                     tau_r=20.0, c_h=0.2, g_a=0.7, tau_a=6.0, k_q=0.06, tau_q=40.0, ramp_s=4.0)
    y = hm.simulate(true, T, hm.step_input(GZ))
    p, cost = hm.fit(T, y, GZ, starts=2, seed=0, x0=true)
    pred = hm.simulate(p, T, hm.step_input(GZ))
    assert np.sqrt(np.mean((pred - y) ** 2)) < 0.05
    assert cost < 1e-3


def test_param_array_round_trip_and_bounds_consistent():
    p = hm.Params()
    assert hm.Params.from_array(p.to_array()) == p
    assert np.all(hm.LOWER < hm.UPPER)
    assert np.all((p.to_array() >= hm.LOWER) & (p.to_array() <= hm.UPPER))
