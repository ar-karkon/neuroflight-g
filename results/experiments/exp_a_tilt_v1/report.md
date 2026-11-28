# Experiment A results — `exp_a_tilt_v1`

Protocol: `docs/validation.md` (registered before fitting). Commit `844654f8a1`, generated 2026-11-28T22:54:45+00:00.

Primary metric: per-subject RMSE of % change over 0–240 s, mean of HR, MAP and BFV; median (IQR) over subjects. Coverage: fraction of samples inside the nominal 90 % interval. Lower RMSE is better.

## Control (LOSO) (n = 16)

| Model | RMSE median (IQR) | Early 0–30 s | Heart rate | Finger MAP | MCA BFV | Coverage | Width |
| --- | --- | --- | --- | --- | --- | --- | --- |
| zero | 13.08 (10.37–15.90) | 9.11 | 16.29 | 8.62 | 12.75 | 0.94 | 60.7 |
| mean_curve | 11.15 (8.61–14.12) | 10.08 | 10.30 | 9.22 | 12.27 | 0.93 | 53.2 |
| static_gain | 10.99 (9.23–14.22) | 10.88 | 10.52 | 9.34 | 12.27 | 0.93 | 52.5 |
| first_order | 10.96 (8.50–14.12) | 10.01 | 10.19 | 9.14 | 12.04 | 0.93 | 52.6 |
| physical | 10.91 (8.47–14.14) | 10.29 | 10.17 | 9.03 | 12.06 | 0.93 | 52.6 |
| hybrid | 12.06 (9.18–16.10) | 10.71 | 9.86 | 9.30 | 13.59 | 0.92 | 63.4 |

## DM (OOD) (n = 15)

| Model | RMSE median (IQR) | Early 0–30 s | Heart rate | Finger MAP | MCA BFV | Coverage | Width |
| --- | --- | --- | --- | --- | --- | --- | --- |
| zero | 13.29 (11.54–15.05) | 11.37 | 14.41 | 12.17 | 12.76 | 0.92 | 61.4 |
| mean_curve | 9.86 (8.23–11.40) | 9.45 | 6.44 | 11.76 | 8.73 | 0.92 | 53.8 |
| static_gain | 9.71 (8.12–11.67) | 10.31 | 6.47 | 11.79 | 8.55 | 0.92 | 53.0 |
| first_order | 9.73 (8.13–11.30) | 8.69 | 6.19 | 11.75 | 8.59 | 0.92 | 53.1 |
| physical | 9.87 (8.25–11.29) | 9.11 | 6.15 | 11.69 | 8.61 | 0.92 | 53.1 |
| hybrid | 10.07 (8.70–13.10) | 9.94 | 7.36 | 12.01 | 8.68 | 0.95 | 64.4 |

## DMOH (OOD) (n = 5)

| Model | RMSE median (IQR) | Early 0–30 s | Heart rate | Finger MAP | MCA BFV | Coverage | Width |
| --- | --- | --- | --- | --- | --- | --- | --- |
| zero | 14.18 (7.85–14.53) | 13.10 | 5.31 | 10.65 | 10.28 | 0.89 | 61.4 |
| mean_curve | 11.88 (7.60–16.24) | 9.77 | 10.84 | 10.28 | 11.02 | 0.90 | 53.8 |
| static_gain | 11.63 (8.21–16.14) | 12.88 | 10.35 | 11.21 | 10.74 | 0.90 | 53.0 |
| first_order | 11.86 (7.38–16.12) | 9.51 | 10.74 | 10.21 | 10.73 | 0.90 | 53.1 |
| physical | 11.83 (7.53–16.14) | 9.33 | 10.70 | 10.36 | 10.67 | 0.90 | 53.1 |
| hybrid | 11.83 (6.94–13.32) | 10.57 | 4.09 | 11.12 | 10.30 | 0.93 | 64.4 |

## Paired comparisons (difference in primary metric, model − reference)

Negative = model better. Bold = 95 % bootstrap CI excludes 0.

| Cohort | Model | Reference | Mean diff | 95 % CI | n |
| --- | --- | --- | --- | --- | --- |
| Control (LOSO) | hybrid | physical | +1.20 | -0.02 to +2.76 | 16 |
| Control (LOSO) | physical | mean_curve | **-0.12** | **-0.17 to -0.06** | 16 |
| Control (LOSO) | hybrid | mean_curve | +1.08 | -0.12 to +2.61 | 16 |
| Control (LOSO) | first_order | static_gain | -0.17 | -0.35 to +0.02 | 16 |
| Control (LOSO) | physical | static_gain | **-0.17** | **-0.35 to -0.00** | 16 |
| Control (LOSO) | mean_curve | zero | -1.87 | -3.86 to +0.31 | 16 |
| DM+DMOH (OOD) | hybrid | physical | -0.03 | -1.17 to +1.08 | 20 |
| DM+DMOH (OOD) | physical | mean_curve | **-0.09** | **-0.14 to -0.04** | 20 |
| DM+DMOH (OOD) | hybrid | mean_curve | -0.13 | -1.27 to +0.98 | 20 |
| DM+DMOH (OOD) | first_order | static_gain | -0.10 | -0.28 to +0.08 | 20 |
| DM+DMOH (OOD) | physical | static_gain | -0.07 | -0.25 to +0.12 | 20 |
| DM+DMOH (OOD) | mean_curve | zero | **-2.19** | **-3.62 to -0.67** | 20 |
| DM (OOD) | hybrid | physical | +0.44 | -0.85 to +1.69 | 15 |
| DM (OOD) | physical | mean_curve | **-0.10** | **-0.15 to -0.04** | 15 |
| DM (OOD) | hybrid | mean_curve | +0.34 | -0.95 to +1.58 | 15 |
| DM (OOD) | first_order | static_gain | -0.11 | -0.32 to +0.11 | 15 |
| DM (OOD) | physical | static_gain | -0.08 | -0.30 to +0.15 | 15 |
| DM (OOD) | mean_curve | zero | **-2.95** | **-4.27 to -1.41** | 15 |
| DMOH (OOD) | hybrid | physical | -1.46 | -3.35 to +0.44 | 5 |
| DMOH (OOD) | physical | mean_curve | -0.08 | -0.17 to +0.02 | 5 |
| DMOH (OOD) | hybrid | mean_curve | -1.54 | -3.48 to +0.34 | 5 |
| DMOH (OOD) | first_order | static_gain | -0.07 | -0.47 to +0.19 | 5 |
| DMOH (OOD) | physical | static_gain | -0.03 | -0.44 to +0.23 | 5 |
| DMOH (OOD) | mean_curve | zero | +0.08 | -3.57 to +3.06 | 5 |

## Physical model parameters (fitted on all 16 controls)

| Parameter | Value |
| --- | --- |
| `s_v` | 0.463 |
| `tau_v` | 25.745 |
| `g_h` | 0.088 |
| `f_h` | 0.160 |
| `tau_h` | 1.000 |
| `g_r` | 0.165 |
| `f_r` | 0.600 |
| `tau_r` | 16.266 |
| `c_h` | 0.100 |
| `g_a` | 0.624 |
| `tau_a` | 2.000 |
| `k_q` | 0.048 |
| `tau_q` | 12.980 |
| `ramp_s` | 13.237 |

Hybrid ridge α (all controls): {'hr_bpm': 1000.0, 'map_mmhg': 1000.0, 'bfv_mean_cm_s': 1000.0}

Environment: Python 3.14.4, NumPy 2.5.5, SciPy 1.18.1, pandas 3.1.1.
