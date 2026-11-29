import numpy as np
import pytest

from neuroflight.ml import evaluation as E
from neuroflight.ml import models as M
from neuroflight.ml.dataset import SubjectCurves

T = np.arange(0.0, 240.0, 1.0)
GZ = np.full_like(T, np.sin(np.radians(80)))
RAW = {"hybrid": {"covariates": ["hr_bpm", "map_mmhg"], "basis_tau_s": [5.0, 30.0, 120.0],
                  "ridge_alphas": [0.1, 10.0, 1000.0]}}


def subject(i, amp, hr0=60.0, noise=0.0, seed=0):
    rng = np.random.default_rng(seed + i)
    base = np.vstack([amp * (1 - np.exp(-T / 20)),
                      -3 * np.exp(-T / 15) * (T / 15),
                      -8 * (1 - np.exp(-T / 10))])
    y = base + noise * rng.normal(size=base.shape)
    return SubjectCurves(f"S{i:04d}", "Control", T, GZ, y,
                         {"hr_bpm": hr0, "map_mmhg": 90.0, "bfv_mean_cm_s": 50.0,
                          "etco2_mmhg": 35.0})


def test_mean_curve_and_zero():
    train = [subject(i, 10 + i) for i in range(4)]
    m = M.MeanCurve().fit(train)
    assert np.allclose(m.predict(train[0])[0, -1], np.mean([10, 11, 12, 13]) * (1 - np.exp(-239 / 20)))
    assert np.all(M.Zero().fit(train).predict(train[0]) == 0)


def test_static_gain_is_constant_in_time():
    train = [subject(i, 12) for i in range(3)]
    p = M.StaticGain().fit(train).predict(train[0])
    assert np.allclose(p, p[:, :1])  # no dynamics


def test_first_order_fits_exponential():
    train = [subject(i, 12) for i in range(3)]
    p = M.FirstOrder().fit(train).predict(train[0])
    assert np.sqrt(np.mean((p[0] - train[0].y[0]) ** 2)) < 0.2


class _FixedCache(M.PhysicalCache):
    """Physical model that predicts zero (isolates the hybrid residual part)."""

    def get(self, train):
        return M.hm.Params(s_v=0.0, g_h=0.0, f_h=0.0, g_r=0.0, f_r=0.0, c_h=0.1, g_a=1.0,
                           k_q=0.0)


def test_hybrid_learns_covariate_dependent_amplitude():
    # HR amplitude grows with baseline HR: the residual model should learn it.
    train = [subject(i, amp=0.5 * hr0 - 20, hr0=hr0) for i, hr0 in enumerate([50, 60, 70, 80, 90])]
    test = subject(9, amp=0.5 * 75 - 20, hr0=75)
    h = M.Hybrid(_FixedCache(), RAW["hybrid"]["covariates"], RAW["hybrid"]["basis_tau_s"],
                 RAW["hybrid"]["ridge_alphas"]).fit(train)
    mean = M.MeanCurve().fit(train).predict(test)
    err_h = np.sqrt(np.mean((h.predict(test)[0] - test.y[0]) ** 2))
    err_m = np.sqrt(np.mean((mean[0] - test.y[0]) ** 2))
    assert err_h < 0.5 * err_m


def test_rmse_window():
    y = np.zeros((3, 240))
    pred = np.zeros((3, 240))
    pred[:, :30] = 2.0
    assert np.allclose(E.rmse(pred, y, T, (0, 30)), 2.0)
    assert np.allclose(E.rmse(pred, y, T, (30, 240)), 0.0)


def test_conformal_quantile_finite_sample():
    res = np.arange(1, 10, dtype=float)[:, None]  # 9 subjects, one point
    q = E.conformal_q(res, 0.9)
    # ceil((9+1)*0.9)/9 = 1.0 -> max residual
    assert q[0] == 9.0


def test_paired_bootstrap_detects_clear_difference():
    d = np.full(16, -1.0) + np.random.default_rng(0).normal(0, 0.1, 16)
    r = E.paired_bootstrap(d, 2000, 0.95, seed=1)
    assert r["excludes_zero"] and r["ci_high"] < 0
    r0 = E.paired_bootstrap(np.random.default_rng(2).normal(0, 1, 16), 2000, 0.95, seed=1)
    assert r0["ci_low"] < r0["mean_diff"] < r0["ci_high"]


def test_calibration_adjustments():
    from neuroflight.ml import calibration as C

    pop = np.vstack([np.full(240, 10.0), np.full(240, -5.0), np.full(240, -8.0)])
    y = pop * 1.5 + 2.0
    cal = T < 30
    off = C.mean_offset(pop, y, cal)
    assert np.allclose(off[:, 0], y[:, 0])  # constant curves: offset is exact
    sc = C.mean_scaled(pop, pop * 1.5, cal)
    assert np.allclose(sc, pop * 1.5)


def test_prior_penalty_keeps_unidentified_parameters_near_prior():
    from neuroflight.biomedical import hemodynamics as hm

    prior = hm.Params()
    y = hm.simulate(prior, T[:30], hm.step_input(0.985))
    p, _ = hm.fit(T[:30], y, 0.985, starts=1, x0=prior, prior=prior, prior_lambda=10.0)
    # tau_q (slow, ~30 s) is barely identifiable from 30 s: stays close to prior
    assert abs(p.tau_q - prior.tau_q) < 5.0


def test_mean_scaled_ignores_missing_observations_in_both_terms():
    from neuroflight.ml import calibration as C

    pop = np.full((3, 240), 10.0)
    y = np.full((3, 240), np.nan)
    y[:, 0] = 20.0  # one valid calibration sample, the rest missing
    out = C.mean_scaled(pop, y, T < 30)
    assert np.allclose(out, 20.0)  # gain 2, not 1/30
