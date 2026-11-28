"""Checks against the real downloaded dataset; skipped when it is absent."""

import numpy as np
import pytest

from neuroflight.biomedical import qc_report
from neuroflight.biomedical.datasets import orthostat as ds

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        len(ds.verify()) != len(ds.SHA256),
        reason="dataset not downloaded (neuroflight-data download --accept-license)",
    ),
]


def test_loader_columns_units_and_time():
    df = ds.load_subject("02")
    assert list(df.columns) == list(ds.COLUMNS) and len(df.columns) == 53
    assert df.t_s.is_monotonic_increasing
    assert 3.0 < 1 / np.median(np.diff(df.t_s)) < 3.5
    assert 60 < df.abp_mmhg.median() < 120  # calibrated mmHg
    assert 20 < df.bfv_r_cm_s.median() < 80  # calibrated cm/s
    assert not df.isna().any().any()


def test_markers_parse():
    m = ds.load_markers("10")
    assert m.code.dtype.kind == "i"
    assert m.t_s.is_monotonic_increasing
    assert not m.code.is_monotonic_increasing  # codes are reused: why time, not code, is used
    assert ds.find_stand_time(m) == pytest.approx(1860.705)


def test_qc_primary_set_is_stable(tmp_path):
    results = qc_report.run()
    primary = [r.subject for r in results if r.usable_for_primary]
    # Locks the documented outcome; a change here must be explained in data/README.md
    assert primary == ["02", "03", "07", "08", "09"]
    jpath, mpath = qc_report.write(results, tmp_path)
    assert "CC BY-NC-SA 4.0" in mpath.read_text()
