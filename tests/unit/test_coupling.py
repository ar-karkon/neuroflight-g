import json

import numpy as np
import pandas as pd
import pytest

from neuroflight.biomedical import hemodynamics as hm
from neuroflight.coupling import flight_physiology as fp

VALID = {"gz_min_g": 0.0, "gz_max_g": 0.985, "max_rate_g_per_s": 0.075, "horizon_s": 240.0}


def test_constant_input_gives_no_change_after_warmup():
    t = np.arange(0, 60, 1 / 60)
    y = hm.simulate_series(hm.Params(), t, np.full_like(t, 1.0))
    assert np.abs(y).max() < 1e-3


def test_load_increase_raises_hr_and_lowers_bfv():
    t = np.arange(0, 120, 0.1)
    gz = np.where(t > 10, 1.2, 1.0)
    hr, _, bfv = hm.simulate_series(hm.Params(), t, gz)
    assert hr[-1] > 0 and bfv[t > 10].min() < 0


def test_domain_flags_level_rate_and_horizon():
    t = np.arange(0, 300, 0.1)
    gz = np.full_like(t, 1.0)
    gz[(t > 20) & (t < 21)] = 1.3  # fast and high
    ok, why = fp.domain_flags(t, gz, VALID)
    assert ok[t < 15].all()
    assert not ok[(t > 20.2) & (t < 20.8)].any()
    assert any("gz_level" in w for w in np.array(why)[(t > 20.2) & (t < 20.8)])
    assert any("gz_rate" in w for w in why)
    assert not ok[t > 241].any() and all("horizon" in w for w in np.array(why)[t > 241])


def test_couple_output_columns_and_alignment():
    t = np.round(np.arange(0, 10, 1 / 60), 9)
    tel = pd.DataFrame({"t_s": t, "gz_pilot_g": 1.0 + 0.01 * np.sin(t)})
    out = fp.couple(tel, hm.Params(), VALID)
    assert list(out.columns) == ["t_s", "gz_pilot_g", "hr_pct", "map_pct", "bfv_pct",
                                 "in_domain", "in_domain_strict", "out_of_domain_reason"]
    assert np.array_equal(out.t_s.to_numpy(), t) and out.in_domain.all()


def test_model_artifact_round_trip(tmp_path):
    metrics = {"experiment": "x", "git_commit": "abc",
               "physical_params_all_controls": hm.Params().as_dict()}
    m = tmp_path / "metrics.json"
    m.write_text(json.dumps(metrics))
    path = fp.export_model_artifact(m, tmp_path / "model.json")
    params, art, sha = fp.load_model(path)
    assert params == hm.Params() and len(sha) == 64
    assert art["validity"]["max_rate_g_per_s"] == pytest.approx(0.985 / hm.Params().ramp_s, rel=1e-3)


def test_strict_domain_carries_history():
    t = np.arange(0, 100, 0.5)
    ok = np.ones(len(t), bool)
    ok[(t >= 10) & (t < 11)] = False
    h = fp.ood_history(t, ok, 30.0)
    # last bad sample at 10.5 s -> affected through 40.5 s
    assert not h[t < 10].any() and h[(t >= 10) & (t <= 40.5)].all() and not h[t > 40.5].any()
