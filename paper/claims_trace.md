# Manual trace of front-matter and discussion numbers

The automatic audit (`docs/claims_audit.md`) checks these sections only literally, so
each number was traced to its source by hand on 2026-11-30 (rows for experiments C2b and F added the same day; rows for the restructured manuscript added 2026-12-01).

| Where | Number | Source |
| --- | --- | --- |
| Abstract | 80° tilt | `data/README.md` (dataset protocol) |
| Abstract | 36 of 57 records | `results/qc/vasoreg_tilt_qc.md` |
| Abstract | 16 controls, 20 with diabetes | `results/qc/vasoreg_tilt_qc.md` (16 control, 15 DM, 5 DMOH) |
| Abstract | 500 Hz vs declared 1000 Hz | `results/qc/vasoreg_corrections.md` (HR ratio 1.07 at 500 Hz, 2.13 at 1000 Hz) |
| Abstract | 41.0 cm/s/V | `results/qc/vasoreg_corrections.md` (median 41.04; 43 of 49 within 40.7–41.7) |
| Abstract | ≈9 % BFV fall | `results/features/vasoreg_tilt_response.md` (−8.5 % at 120–180 s) |
| Abstract | −0.12 points | `results/experiments/exp_a_tilt_v1/report.md` (physical − mean curve, controls) |
| Abstract | first 30–60 s | `configs/experiments/exp_a2_calibration.toml` |
| Abstract | 58–71 % vs 100 % | `results/experiments/exp_c_agents_v1/report.md` |
| Abstract | 83–88 % (Qwen-3.8-Flash) | `results/experiments/exp_c2b_qwen38flash_jsonobject/summary.csv` (multi 0.833, single 0.875) |
| Abstract | 888 G-LOC episodes | Whinnery & Forster 2013 [30]; `docs/virtual_pilot.md` |
| Abstract | phase margins 87.4–93.5° | `results/experiments/exp_f_recovery_v1/design.json` (nz_pm_deg) |
| Abstract | 400 manoeuvres; 86.1 %, 88.9 %, 41.3 % | `results/experiments/exp_f_recovery_v1/summary.json` (S1, S3, S2 prevention_rate) |
| Abstract | 5 g for 3 s; 7.5 g; 2 s after G-LOC | `docs/validation.md` (experiment F registration: S3, S2, S4) |
| Abstract | 34.5 % | `summary.json` HF3 rate 0.3452 (87 of 252) |
| §7 | about 13 s from G-LOC to impact | `summary.json` S0_gloc_time_to_impact median 13.3 s |
| Persian abstract | same numbers as the English abstract | rows above |
| Highlights / Abstract | 288 of 400; 86.1 % (81.6–89.6 %); 88.9 %; 41.3 % | `results/experiments/exp_f_recovery_v1/summary.json` (s0_gloc; S1, S3, S2 prevention_rate and CI) |
| Highlights / Abstract | 135 vs 6 discordant cases | `summary.json` HF2.S2 (s1_only_prevents, other_only_prevents) |
| Highlights / Abstract / §8.2 | 13.3 s; 34.5 % | `summary.json` S0_gloc_time_to_impact.median_s; HF3.rate |
| Abstract | 715 recovery episodes | Whinnery, Forster & Rogers 2014 [31]; `docs/virtual_pilot.md` |
| Abstract | PM 87.4–93.5°, GM 23.5–30.9 dB | `results/experiments/exp_f_recovery_v1/design.json` margins |
| Abstract | up to 14.4 g | `results/experiments/exp_f_recovery_v1/verification.json` v2_load (25 kft, 600 KCAS) |
| Highlights / Abstract / §8.4 | 58–71 % → 83–88 % | `exp_c_agents_v1/summary.csv` (0.583, 0.708); `exp_c2b_qwen38flash_jsonobject/summary.csv` (0.833, 0.875) |
| §8.1 | 86.1 %, 88.9 %, 41.3 % | as above |
| §8.3 | ≈17 % | 1 − 10.91 / 13.08 (see row below) |
| §2 | 848 screened, 136 included | `docs/literature/prisma.json` |
| §7 | ≈17 % of error removed | 1 − 10.91 / 13.08 = 0.166 (`exp_a_tilt_v1/report.md`, median RMSE physical vs zero) |
| §7 | 55–75 years | `data/README.md` (cohort description) |
| §6.4 | 8 rejected answers, 7 uninspected, 18 denied | `results/experiments/exp_c_agents_v1/analysis.md` |
| §3.1 | 86 adults; 49 / 31 / 6 | `data/README.md` (cohort description from the dataset documentation) |
| §3.1 | 57 day-2 records; 122 files | `results/qc/vasoreg_corrections.md` (57 records); `data/README.md` (122 files, SHA-256 verified) |
| §3.1 | 1.07, n = 49; ≈2.1; 41.0 in 43 of 49 | `results/qc/vasoreg_corrections.md` |
| §3.1 | marker table covers 33 subjects | `data/README.md` (marker-table findings) |
| §3.1 | 280–400 s; [−120, +300] s | `results/qc/vasoreg_tilt_qc.md` (rules block) |
| §3.1 | HR rose in 33 of 36 | `results/qc/vasoreg_tilt_qc.md` |
| §3.1 | 36 subjects (16 / 15 / 5) | `results/qc/vasoreg_tilt_qc.md` |

## Prohibited-claim scan

The supervisor's prohibited-claim patterns (`supervisor/core.py`) were applied to every
manuscript sentence. They matched only one sentence, in §4.4, which lists the claim
categories the gate blocks ("diagnosis, fitness-to-fly, G-tolerance, G-LOC prediction").
That sentence describes the gate and makes no claim.
