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
| Status | Downloaded and SHA-256 verified 2026-11-29; QC report in `results/qc/orthostat_qc.md` |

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
5. **QC after download (rule-based, `neuroflight-data qc`): only 5 of 10
   subjects (02, 03, 07, 08, 09) have usable ABP and BFV around the stand.**
   01: protocol shifted, no stand marker, ABP drifts 300→25 mmHg;
   04: ABP falls to ~28 mmHg during the stand (likely tonometer artefact);
   05: author-excluded, left BFV ≡ 0; 06: ABP ~13–45 mmHg (calibration);
   10: ABP flat at −95 mmHg (sensor failure). Subjects 04, 06, 10 still have
   usable BFV.
6. **File-format quirks handled by the loader:** header has non-UTF-8 bytes
   and mislabelled NIRS columns (column order from the README is used);
   rows carry 10 trailing empty fields; sampling is irregular
   (0.29–0.54 s, ~3.3 Hz); marker codes are reused inconsistently across
   subjects, so the stand-up is located by time (1840–1885 s).
7. Consider adding a second dataset with beat-to-beat data (e.g. PhysioNet
   "Cerebral Vasoregulation in Diabetes") once licences are reviewed —
   assessed below.

### PhysioNet `cerebral-vasoreg-diabetes` v1.0.0 (primary dataset)

Initially assessed from metadata; `description` + `tilt_day2` subsets
(122 files, 1.4 GB) downloaded and SHA-256 verified 2026-11-29 via
`neuroflight-data download vasoreg --accept-license`. QC report:
`results/qc/vasoreg_tilt_qc.md`.

| Field | Value |
| --- | --- |
| Citation | Novak V et al. Cerebral Vasoregulation in Diabetes (v1.0.0). PhysioNet, 2020. doi:10.13026/m40k-4758 (cite exact author list from the page) |
| Access | Open access; 3.0 GB total (2.0 GB zip) |
| Licence | **CC BY 4.0** (page and `LICENSE.txt` agree) — attribution only, commercial use allowed |
| Cohort | 86 adults aged 55–75: 49 control, 31 type-2 diabetes (DM), 6 DM with orthostatic hypotension (DMOH) |
| Format | WFDB (`.dat` + `.hea`), 16-bit, readable with the `wfdb` package |
| Head-up tilt, day 1 (`Head-up-tilt_Day1`) | 59 subjects (30 C / 25 DM / 4 DMOH); 1000 Hz, ~8 min; marker, ECG, **finger ABP waveform (Finapres)**, respiration, O₂, CO₂. **No TCD.** |
| Head-up tilt, day 2 (`Head-up-tilt_Day2`) | 57 subjects (28 C / 24 DM / 5 DMOH); 1000 Hz, ~25 min; marker, ECG, finger ABP waveform, **right/left MCA BFV waveforms**, radial flow, respiration, end-tidal O₂/CO₂. Protocol: supine rest, Valsalva, hyperventilation, CO₂ rebreathing, **80° head-up tilt** ×2 (second with CO₂ rebreathing). ≈30 MB/subject, ≈1.7 GB |
| Sit-to-stand (`Sit-to-stand`) | 31 subjects (17 C / 12 DM / 2 DMOH); 1000 Hz, ~17 min; same cardiovascular + TCD channels plus force-plate sway; 5 min sit → 3 min stand (eyes open) → 5 min sit → 3 min stand (eyes closed). ≈32 MB/subject, ≈1 GB |
| Markers | Channel 1 of each record plus per-subject marker CSVs (day 1/day 2) |

**Fit for the research questions — clearly better than the first dataset:**

1. **Beat-to-beat data.** 1000 Hz finger ABP and MCA BFV waveforms allow
   per-beat MAP, systolic/diastolic, HR (from ECG) and mean BFV — the
   transient-response targets RQ1 needs.
2. **Passive 80° tilt is a controlled hydrostatic load.** The head-to-foot
   gravity component is g·sin(80°) ≈ 0.98 g, a known, quantitative input
   for a physics model. This is the closest public analogue to a +Gz
   change and maps directly onto `gz_pilot_g` in the flight telemetry
   (still 1 g, so no claim beyond normal gravity).
3. **Size.** ~28 controls with tilt + TCD (day 2) instead of 5 usable
   subjects; two tilts per subject and two stands per subject in
   sit-to-stand give within-subject repeats.
4. **Built-in out-of-domain test for RQ2.** Train on controls, test
   uncertainty/OOD detection on DM and DMOH subjects. This is a
   population shift, not a diagnostic task; no diabetes classification.
5. **CO₂ channel** allows controlling for end-tidal CO₂, a major driver of
   cerebral blood flow that would otherwise confound BFV responses.

**Caveats:** older adults (55–75), not a pilot population; finger ABP
(Finapres) needs hydrostatic height correction during tilt and may
contain physiocal/recalibration gaps; MCA channels may be empty for some
subjects ("empty channels not recorded"); signal quality and marker
consistency are unknown until data are inspected; Portapress and MRI data
were not uploaded.

**Decision:** `Head-up-tilt_Day2` is the primary dataset for the medical
core; the orthostatic dataset is kept as a small external check.

**Findings after download (all 57 day-2 records inspected):**

1. **Header sampling rate is wrong.** WFDB headers say 1000 Hz; the
   dataset's channel table says 500 Hz. Only 500 Hz is consistent with
   physiology and protocol: XQRS heart rate / study-reported tilt-baseline
   HR has median 1.07 (n = 49; 1000 Hz would give ≈ 2.1), marker-defined
   tilts last ≈ 308 s (protocol 5 min) and hyperventilation ≈ 180 s
   (protocol 3 min). The loader overrides the header with 500 Hz and
   refuses records whose header differs from 1000 Hz.
2. **MCA BFV is stored in volts, not cm/s.** Baseline means match the
   study's summary table with a constant factor of **41.0 cm/s per V**
   (43/49 subjects within 40.7–41.7; the six outliers have rounded,
   apparently hand-entered summary values). The loader applies this factor;
   absolute BFV carries this calibration assumption, relative change does not.
3. Finger ABP (Finapres) and end-tidal CO₂ are already in mmHg. The O₂
   channel's units are unclear and it is not used.
4. **Markers are partly inconsistent.** The per-subject marker table covers
   33 subjects and gives wrong ordinals for some (implied "tilts" of
   42–73 s). Rule fixed before modelling: accept the table's tilt ordinal
   if the tilt lasts 280–400 s, else accept pulse 10 in records with the
   modal 14-pulse sequence under the same duration check, else exclude.
   Heart rate is never used for selection.
5. **Result: first tilt identified in 37/57 records; primary analysis set
   36 subjects (16 control, 15 DM, 5 DMOH)** with usable ABP and ≥1 BFV
   in [−120 s, +300 s]. Independent timing check: HR rose after the
   identified onset in 33/36.
6. **Beat-to-beat features** (`neuroflight-data features vasoreg`):
   95–100 % valid beats in all 36 subjects; orthostatic response directions
   as expected (see `docs/physiology.md`, `results/features/`).
