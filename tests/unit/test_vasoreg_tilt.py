import numpy as np
import pytest

from neuroflight.biomedical import qc_vasoreg as qc
from neuroflight.biomedical.datasets import vasoreg as ds

FS = ds.TILT_DAY2_FS_HZ


def marker_signal(times_s, length_s, fs=FS, width_s=0.2, bounce=False):
    m = np.zeros(int(length_s * fs))
    for t in times_s:
        a = int(t * fs)
        m[a:a + int(width_s * fs)] = 1.0
        if bounce:  # second edge 0.5 s later, as seen in some records
            b = a + int(0.5 * fs)
            m[b:b + int(width_s * fs)] = 1.0
    return m


def test_marker_pulses_debounces_close_edges():
    m = marker_signal([10.0, 50.0, 120.0], 200, bounce=True)
    assert ds.marker_pulses(m) == pytest.approx([10.0, 50.0, 120.0], abs=1.5 / FS)


def modal(onset=1700.0, dur=310.0):
    # 14 pulses; pulse 10 = tilt onset, 11 = tilt end
    before = list(np.linspace(5, onset - 400, 9))
    return before + [onset, onset + dur, onset + dur + 200, onset + dur + 250, onset + dur + 560]


def test_first_tilt_from_table_when_duration_valid():
    p = modal()
    r = ds.find_first_tilt(p, {"tilt1": 10})
    assert r["source"] == "marker_table" and r["onset_s"] == 1700.0
    assert r["duration_s"] == pytest.approx(310.0)


def test_falls_back_to_modal_when_table_index_gives_wrong_duration():
    p = modal()
    r = ds.find_first_tilt(p, {"tilt1": 12})  # wrong ordinal -> 50 s "tilt"
    assert r["source"] == "modal_14_pulse" and r["ordinal"] == 10


def test_modal_rule_requires_14_pulses():
    p = modal()[:-1]
    assert ds.find_first_tilt(p, None)["source"] is None


def test_duration_outside_protocol_rejected():
    p = modal(dur=120.0)  # aborted tilt
    assert ds.find_first_tilt(p, {"tilt1": 10})["source"] is None


def test_marker_table_parsed_by_position(tmp_path):
    d = tmp_path / "Data_Description"
    d.mkdir()
    header = ("Subject ID,Group,Start 10 min,Val 1,End,Val 2,End,Val 3,End,Val 4,End,"
              "Hyper,End,Hypo,End,Tilt,End,Hypo,Tilt,End tilt,Notes\r\n")
    rows = ("S0030,Control,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,\r\n"
            "S0059,Control,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,poor window\r\n")
    (d / "GE-71_Head-up-tilt-Day2_Markers_per_subject.csv").write_text(header + rows, encoding="latin-1")
    t = ds.load_marker_table(tmp_path)
    assert t["S0030"]["tilt1"] == 14 and t["S0030"]["tilt1_end"] == 15
    assert t["S0059"]["tilt1"] is None and "poor" in t["S0059"]["notes"]


def test_subject_id_validation():
    with pytest.raises(ValueError):
        ds.tilt_record_path("30")


def test_abp_and_bfv_checks():
    t = np.arange(0, 60, 1 / FS)
    good_abp = 90 + 20 * np.sin(2 * np.pi * 1.1 * t)
    assert qc.check_abp(good_abp, FS).usable
    assert not qc.check_abp(np.full_like(t, 90.0), FS).usable
    assert not qc.check_abp(good_abp - 70, FS).usable
    assert qc.check_bfv(50 + 10 * np.sin(t)).usable
    assert not qc.check_bfv(np.zeros_like(t)).usable


def test_heart_rate_on_synthetic_ecg():
    fs = FS
    t = np.arange(0, 60, 1 / fs)
    ecg = np.zeros_like(t)
    for beat in np.arange(0.5, 60, 60 / 72):  # 72 bpm
        ecg += 1.5 * np.exp(-((t - beat) ** 2) / (2 * 0.01 ** 2))
    bt, hr = qc.heart_rate(ecg, fs, 0.0)
    assert np.median(hr) == pytest.approx(72, abs=2)
