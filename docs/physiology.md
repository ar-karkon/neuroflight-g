# Physiology data pipeline (implemented parts)

Describes only what exists in code. All numbers below are descriptive
outputs of the pipeline, not model results.

## Primary dataset: day-2 80° head-up tilt

`neuroflight-data download vasoreg --accept-license` →
`neuroflight-data qc vasoreg` → `neuroflight-data features vasoreg`

1. **Loading** (`biomedical/datasets/vasoreg.py`): sampling rate corrected
   to 500 Hz (headers wrongly say 1000 Hz); MCA BFV scaled by 41.0 cm/s/V;
   first tilt located from markers with a fixed duration rule (280–400 s).
2. **QC** (`biomedical/qc_vasoreg.py`): ABP and BFV plausibility in
   [−120, +300] s around onset → 36 of 57 records in the primary set.
3. **Beats** (`biomedical/beats.py`): ECG R peaks (WFDB XQRS); per R–R
   interval SBP/DBP/MAP and BFV mean/systolic/diastolic; breath-by-breath
   end-tidal CO₂ interpolated to beats. Beats are flagged, not dropped:
   RR outside 0.4–1.7 s or >30 % from local median, MAP outside
   30–200 mmHg, pulse pressure < 10 mmHg (Finapres physiocal), BFV outside
   5–200 cm/s. Valid-beat fraction: 95–100 % in all 36 subjects.
4. **Features** (`biomedical/features_vasoreg.py`): valid beats on a 1 Hz
   grid (no interpolation across gaps > 3 s), bilateral mean BFV, and the
   hydrostatic input `gz_body_g` = sin(80°) = 0.985 from onset to the
   tilt-end marker, 0 otherwise (step; table transit time is not recorded),
   and a `tilted` flag. Return-to-supine samples are excluded from tilt
   response summaries and the figure (3 subjects end before +300 s). Per-subject files go to
   `data/processed/vasoreg_tilt/` (not committed); aggregated tables to
   `results/features/`; figure to `paper/figures/vasoreg_tilt_time_course.png`.

## Face validity (descriptive, all 36 subjects, median % change from [−60, 0) s)

| | 0–30 s | 30–60 s | 120–180 s |
| --- | --- | --- | --- |
| Heart rate | +6.3 | +10.9 | +13.7 |
| Finger MAP | −6.3 | −0.9 | +0.1 |
| MCA BFV (mean) | −5.7 | −9.3 | −8.5 |
| End-tidal CO₂ | −8.0 | −8.0 | −4.1 |

These directions match the known orthostatic response (tachycardia,
transient pressure dip, ~10 % fall in MCA velocity, hypocapnia). The DMOH
subgroup (n = 5) shows the expected autonomic-failure pattern: blunted HR
rise (+3 %) and a larger early MAP fall (−14.5 %). Group sizes are small and
no statistical comparison has been made.

## Known limitations of this pipeline

- Finger ABP is not brachial/aortic pressure; Finapres height correction
  during tilt is undocumented, so hydrostatic offsets may be present.
- Absolute BFV depends on the recovered 41.0 cm/s/V factor.
- Tilt onset is the marker time; the table needs a few seconds to reach 80°.
- Older adults (55–75), not a pilot population; 1 g only.
