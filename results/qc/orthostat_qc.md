# QC report: PhysioNet orthostatic dataset v1.0

Primary analysis set (ABP + ≥1 BFV usable): **5 of 10** — subjects 02, 03, 07, 08, 09.

| Subject | Author-excluded | Stand marker [s] | Max gap [s] | ABP | BFV right | BFV left | Primary |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | no | — | — | ✗ no stand-up marker in search window | ✗ no stand-up marker in search window | ✗ no stand-up marker in search window | no |
| 02 | no | 1861.4 | 0.33 | ok | ok | ok | **yes** |
| 03 | no | 1862.3 | 0.32 | ok | ok | ok | **yes** |
| 04 | no | 1861.0 | 0.32 | ✗ 5-s level 28-114 mmHg outside 50-150 | ok | ok | no |
| 05 | yes | — | — | ✗ no stand-up marker in search window | ✗ no stand-up marker in search window | ✗ no stand-up marker in search window | no |
| 06 | no | 1860.6 | 0.32 | ✗ 5-s level 13-45 mmHg outside 50-150 | ok | ok | no |
| 07 | no | 1863.1 | 0.32 | ok | ok | ✗ 6% of samples below 5 cm/s | **yes** |
| 08 | no | 1861.9 | 0.47 | ok | ok | ok | **yes** |
| 09 | no | 1862.9 | 0.32 | ok | ok | ok | **yes** |
| 10 | no | 1860.7 | 0.47 | ✗ flat signal (std 0.38 mmHg); 5-s level -95--94 mmHg outside 50-150 | ok | ok | no |

## Rules

Applied to the window [-120 s, +60 s] around the stand-up marker (marker in 1840–1885 s closest to 1860 s; marker codes are inconsistent across subjects so time is used).

```json
{
  "window_s": [
    -120.0,
    60.0
  ],
  "smooth_s": 5.0,
  "abp_level_mmhg": [
    50.0,
    150.0
  ],
  "abp_min_std_mmhg": 1.0,
  "bfv_level_cm_s": [
    20.0,
    120.0
  ],
  "bfv_max_dropout_frac": 0.05,
  "bfv_dropout_cm_s": 5.0,
  "max_gap_s": 1.0
}
```

Rules were fixed after a visual exploratory inspection of the raw signals and before any modelling. Sensitivity analyses that relax them (e.g. keeping subject 04, whose ABP falls to ~28 mmHg during the stand, most likely a tonometer motion artefact) must be reported separately.

---

Derived from Eke A, Mukli P, Stylianou O, Hartmann A. Two-tiered response of cardiorespiratory-cerebrovascular networks to orthostatic challenge (v1.0). PhysioNet, 2021. doi:10.13026/73w7-x881. Licensed CC BY-NC-SA 4.0; this summary is shared under the same licence.
