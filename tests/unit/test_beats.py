import numpy as np
import pytest

from neuroflight.biomedical import beats

FS = 500.0


def synthetic(hr=60.0, dur=60.0, map_=90.0, pp=40.0, bfv=50.0, fs=FS):
    t = np.arange(0, dur, 1 / fs)
    period = 60.0 / hr
    phase = (t % period) / period
    ecg = np.zeros_like(t)
    for b in np.arange(0.3, dur, period):
        ecg += 1.2 * np.exp(-((t - b) ** 2) / (2 * 0.008 ** 2))
    # pulse: fast rise, slow decay; scaled to target MAP/PP
    shape = np.exp(-phase * 4)
    shape = (shape - shape.mean()) / (shape.max() - shape.min())
    abp = map_ + pp * shape
    bfv_w = bfv + 15 * shape
    co2 = 20 + 18 * np.clip(np.sin(2 * np.pi * t / 4.0), 0, None)  # 15 breaths/min, peak 38
    return t, ecg, abp, bfv_w, co2


def test_beat_features_recover_known_values():
    t, ecg, abp, bfv, co2 = synthetic(hr=72, map_=90, pp=40, bfv=50)
    df = beats.beat_table(FS, ecg, abp, bfv, None, co2)
    core = df.iloc[2:-2]
    assert core.valid_hemo.all()
    assert core.hr_bpm.median() == pytest.approx(72, abs=1)
    assert core.map_mmhg.median() == pytest.approx(90, abs=1.5)
    assert core.pp_mmhg.median() == pytest.approx(40, abs=2)
    assert core.bfv_r_mean_cm_s.median() == pytest.approx(50, abs=1)
    assert core.etco2_mmhg.median() == pytest.approx(38, abs=1)
    assert not core.valid_bfv_l.any()  # no left channel given


def test_flat_pressure_segment_flagged():
    t, ecg, abp, bfv, co2 = synthetic()
    abp[(t > 20) & (t < 25)] = 90.0  # Finapres physiocal-like flat segment
    df = beats.beat_table(FS, ecg, abp, bfv, None, co2)
    bad = df[(df.t_s > 20.5) & (df.t_s < 23.5)]
    assert len(bad) and not bad.valid_hemo.any()
    assert (bad.reason.str.contains("low_pulse_pressure")).all()


def test_missed_beat_flagged_as_rr_jump():
    t, ecg, abp, bfv, co2 = synthetic(hr=60)
    ecg[(t > 30.1) & (t < 30.5)] = 0.0  # drop the beat at 30.3 s
    df = beats.beat_table(FS, ecg, abp, bfv, None, co2)
    long = df[df.rr_s > 1.5]
    assert len(long) == 1 and not long.valid_hemo.iloc[0]


def test_grid_interpolates_but_not_across_gaps():
    t, ecg, abp, bfv, co2 = synthetic(hr=60)
    df = beats.beat_table(FS, ecg, abp, bfv, None, co2)
    df.loc[(df.t_s > 20) & (df.t_s < 30), "valid_hemo"] = False
    g = beats.to_grid(df, 0, 59, 1.0)
    assert np.allclose(np.diff(g.t_s), 1.0)
    # beats valid up to ~20.5 s and from ~30.5 s; > 3 s away only for 24-27 s
    assert g.loc[g.t_s.between(24, 27), "map_mmhg"].isna().all()
    assert g.loc[g.t_s.between(5, 15), "map_mmhg"].notna().all()


def test_post_tilt_samples_excluded_from_response_and_gz():
    """Regression: a tilt ending before +300 s must not leak recovery samples
    into late windows or carry the tilted hydrostatic input."""
    import pandas as pd

    from neuroflight.biomedical import features_vasoreg as feat

    t = np.arange(-120.0, 301.0, 1.0)
    end_rel = 291.0
    hr = np.where(t < 0, 60.0, 72.0)
    hr[t >= end_rel] = 30.0  # recovery values that must not be averaged in
    grid = pd.DataFrame({"t_s": t, "hr_bpm": hr})
    for v in feat.VARIABLES:
        if v != "hr_bpm":
            grid[v] = 1.0
    grid["tilted"] = feat.tilted_mask(t, end_rel)
    grid["gz_body_g"] = feat.gz_body(t, end_rel)

    assert grid.loc[grid.t_s >= end_rel, "gz_body_g"].eq(0).all()
    assert grid.loc[grid.t_s.between(0, end_rel - 1), "gz_body_g"].gt(0.98).all()

    beats_df = pd.DataFrame({"valid_hemo": [True]})
    row = feat.response_summary("S0000", "Control", grid, beats_df)
    assert row["hr_bpm_late_240_300_pct"] == pytest.approx(20.0)
    assert row["tilt_end_rel_s"] == pytest.approx(end_rel)
