"""Checks against the downloaded day-2 tilt data; skipped when absent."""

import numpy as np
import pytest

from neuroflight.biomedical import qc_vasoreg as qc
from neuroflight.biomedical.datasets import vasoreg as ds


def _have_data() -> bool:
    try:
        return all(ds.verify(subsets=("description", "tilt_day2")).values())
    except ds.DatasetIntegrityError:
        return False


pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not _have_data(), reason="tilt_day2 not downloaded"),
]


def test_corrected_sampling_rate_gives_physiological_heart_rate():
    rec = ds.load_tilt_record("S0030", channels=["ecg"])
    seg = slice(0, int(300 * rec["fs"]))
    _, hr = qc.heart_rate(rec["ecg_mv"][seg], rec["fs"], 0.0)
    assert 60 < np.median(hr) < 95  # study summary: 71.6 bpm at tilt baseline
    assert rec["t_s"][-1] / 60 == pytest.approx(50.1, abs=0.2)  # minutes at 500 Hz


def test_bfv_calibrated_to_cm_s():
    rec = ds.load_tilt_record("S0030", channels=["mcar"])
    base = rec["bfv_r_cm_s"][: int(600 * rec["fs"])].mean()
    assert base == pytest.approx(73.6, rel=0.03)  # summary table mn_MCAR baseline


def test_primary_set_is_stable():
    results = qc.run()
    primary = [r for r in results if r.usable_for_primary]
    groups = {}
    for r in primary:
        groups[r.group] = groups.get(r.group, 0) + 1
    # Locks the documented outcome; a change must be explained in data/README.md
    assert len(results) == 57 and len(primary) == 36
    assert groups == {"Control": 16, "DM": 15, "DMOH": 5}


def test_tilt_features_show_expected_orthostatic_direction(tmp_path):
    """Face validity on real data: HR up, MCA BFV down after 80° tilt (all subjects)."""
    from neuroflight.biomedical import features_vasoreg as feat

    qc.write(qc.run(), tmp_path)
    summary = feat.run(tmp_path / "vasoreg_tilt_qc.json", tmp_path / "proc")
    assert len(summary) == 36 and summary.included.all()
    assert summary["hr_bpm_w120_180_pct"].median() > 5
    assert summary["bfv_mean_cm_s_w30_60_pct"].median() < -3
    g = (tmp_path / "proc" / "S0030_grid1hz.csv")
    assert g.exists()
