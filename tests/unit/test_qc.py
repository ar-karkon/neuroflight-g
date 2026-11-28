import numpy as np
import pandas as pd
import pytest

from neuroflight.biomedical import qc
from neuroflight.biomedical.datasets import orthostat as ds

STAND = 1860.0


def recording(abp=None, bfv_r=None, bfv_l=None, fs=3.3, t0=1600.0, t1=2000.0):
    t = np.arange(t0, t1, 1 / fs)
    rng = np.random.default_rng(0)
    n = len(t)
    data = {c: np.zeros(n) for c in ds.COLUMNS}
    data["t_s"] = t
    data["abp_mmhg"] = abp(t) if abp else 90 + 10 * np.sin(2 * np.pi * 1.1 * t) + rng.normal(0, 1, n)
    data["bfv_r_cm_s"] = bfv_r(t) if bfv_r else 55 + rng.normal(0, 3, n)
    data["bfv_l_cm_s"] = bfv_l(t) if bfv_l else 50 + rng.normal(0, 3, n)
    return pd.DataFrame(data, columns=list(ds.COLUMNS))


def test_clean_subject_is_primary():
    r = qc.subject_qc("02", recording(), STAND)
    assert r.usable_for_primary
    assert all(c.usable for c in r.channels.values())
    assert r.median_fs_hz == pytest.approx(3.3, rel=1e-3)


def test_flat_abp_rejected():
    r = qc.subject_qc("10", recording(abp=lambda t: np.full_like(t, -95.0)), STAND)
    abp = r.channels["abp_mmhg"]
    assert not abp.usable and any("flat" in m for m in abp.reasons)
    assert not r.usable_for_primary


def test_implausible_abp_level_rejected():
    r = qc.subject_qc("06", recording(abp=lambda t: 35 + 5 * np.sin(t)), STAND)
    assert not r.channels["abp_mmhg"].usable


def test_artefact_outside_window_is_ignored():
    # huge excursion long before the analysis window must not matter
    def abp(t):
        x = 90 + 10 * np.sin(2 * np.pi * 1.1 * t)
        x[t < 1700] = 300
        return x

    assert qc.subject_qc("x", recording(abp=abp), STAND).channels["abp_mmhg"].usable


def test_bfv_dropout_rejects_one_side_only():
    def lost(t):
        x = np.full_like(t, 50.0)
        x[::10] = 0.0  # 10 % dropouts
        return x

    r = qc.subject_qc("07", recording(bfv_l=lost), STAND)
    assert not r.channels["bfv_l_cm_s"].usable
    assert r.channels["bfv_r_cm_s"].usable
    assert r.usable_for_primary  # one BFV side is enough


def test_missing_marker_makes_subject_unusable():
    r = qc.subject_qc("01", recording(), None)
    assert not r.usable_for_primary and r.n_samples_window == 0


def test_author_exclusion_respected():
    assert not qc.subject_qc("05", recording(), STAND, excluded_by_authors=True).usable_for_primary


def test_sampling_gap_rejects():
    df = recording()
    df = df[~df.t_s.between(1850, 1853)]  # 3 s hole inside the window
    r = qc.subject_qc("x", df, STAND)
    assert not any(c.usable for c in r.channels.values())


@pytest.mark.parametrize(
    "times,expected",
    [
        ([3.3, 1801.1, 1851.7, 1861.4, 1922.5], 1861.4),  # closest to 1860 wins
        ([3.3, 1632.7, 1920.5, 1981.5], None),  # shifted protocol: no marker
        ([1802.4, 1834.1, 1860.7, 1921.1], 1860.7),
    ],
)
def test_find_stand_time(times, expected):
    m = pd.DataFrame({"code": range(len(times)), "t_s": times})
    assert ds.find_stand_time(m) == expected
