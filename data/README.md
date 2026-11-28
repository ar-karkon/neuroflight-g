# Data

- `raw/` — original downloads, **never committed** and never modified. Kept
  only as permitted by each dataset's licence / data-use agreement.
- `processed/` — derived files, reproducible from `raw/` by scripts in
  `src/neuroflight/biomedical/`. Not committed by default.

Before using a dataset, record in this file: source URL, version, licence,
access date, number of subjects, channels, sampling rates, units and known
missing data. Do not send raw human data or identifiers to any external LLM
service.

## Registered datasets

### PhysioNet `cardioresp-response-orthostat` v1.0

| Field | Value |
| --- | --- |
| Citation | Eke A, Mukli P, Stylianou O, Hartmann A. Two-tiered response of cardiorespiratory-cerebrovascular networks to orthostatic challenge (v1.0). PhysioNet, 2021. doi:10.13026/73w7-x881 |
| Access | Open access; 17.8 MB uncompressed, 23 files |
| Licence | `LICENSE.txt` in the files is **CC BY-NC-SA 4.0**; the project page lists the PhysioNet Contributor Review Health Data License 1.5.0. Treat as non-commercial; shared derived data must keep attribution and ShareAlike. |
| Subjects | 10 recruited (26.3 ± 3.7 y, 5 F / 5 M), healthy; subject 05 excluded by authors (no TCD window) → 9 usable |
| Protocol | ~30 min seated rest → ~1 min active stand → ~1 min sit; one stand per subject |
| Channels | right/left MCA BFV (cm/s), radial tonometric ABP (mmHg), respiration (uncalibrated), 48 raw NIRS intensities (16 ch × 850/730/805 nm) |
| Sampling | all channels linearly resampled to ~3 Hz from 100 Hz |
| Integrity | SHA-256 for every file pinned in `src/neuroflight/biomedical/datasets/orthostat.py` |
| Code | `neuroflight-data download --accept-license`, `neuroflight-data verify` |
| Status | Not yet downloaded (2026-11-29) |

**Consequences for the research plan (Phase 0 findings):**

1. **3 Hz resampling.** Beat-to-beat ABP/MAP, systolic/diastolic values and
   pulsatile BFV cannot be recovered; 3 Hz linear interpolation of a ~1 Hz
   pulsatile waveform aliases. Targets must be low-frequency trends
   (e.g. ≥ 2–5 s moving averages), not beat-level features.
2. **n = 9, one stand each, ~60 s.** Very small for data-driven models;
   leave-one-subject-out is the only sensible split, and deep models are not
   justified. Results will have wide subject-level intervals.
3. **Motion artefacts** at the stand/sit transitions are reported by the
   authors, who excluded the earliest phase. The initial transient — the
   most relevant part for RQ1 — is the least reliable.
4. **Active stand, not tilt / not acceleration.** Validity does not extend
   to flight loads; the coupling with flight telemetry stays exploratory.
5. Consider adding a second dataset with beat-to-beat data (e.g. PhysioNet
   "Cerebral Vasoregulation in Diabetes") once licences are reviewed.
