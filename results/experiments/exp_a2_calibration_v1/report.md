# Experiment A2 (exploratory) — `exp_a2_calibration_v1`

Commit `eb131af666`. RMSE of % change over [T_cal, 240) s, mean of HR, MAP, BFV; median over subjects. Lower is better.

`physical_individual_guarded` is a **post-hoc** variant (added after the registered run showed unstable individual fits): fits whose simulated response leaves ±60 % fall back to population parameters. Paired comparisons use means, which unstable fits dominate; medians are robust.

Guard at T_cal = 30 s: 2 of 36 individual fits rejected (S0099, S0105).
Guard at T_cal = 60 s: 3 of 36 individual fits rejected (S0098, S0099, S0131).

## T_cal = 30 s

| Cohort | mean_curve | mean_offset | mean_scaled | physical_population | physical_individual | physical_individual_l0.1 | physical_individual_l10 | physical_individual_guarded |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Control (LOSO pop.) (n=16) | 10.96 | 9.46 | 10.77 | 10.84 | 11.88 | 13.08 | 9.72 | 11.88 |
| DM (pop. = controls) (n=15) | 9.90 | 8.30 | 9.15 | 9.76 | 12.34 | 11.41 | 11.72 | 12.31 |
| DMOH (pop. = controls) (n=5) | 12.02 | 9.44 | 7.08 | 11.99 | 11.66 | 11.67 | 9.04 | 11.66 |

## T_cal = 60 s

| Cohort | mean_curve | mean_offset | mean_scaled | physical_population | physical_individual | physical_individual_l0.1 | physical_individual_l10 | physical_individual_guarded |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Control (LOSO pop.) (n=16) | 11.08 | 9.10 | 9.95 | 10.90 | 9.82 | 9.80 | 9.82 | 9.82 |
| DM (pop. = controls) (n=15) | 9.99 | 7.86 | 8.78 | 9.86 | 8.29 | 10.68 | 8.22 | 8.29 |
| DMOH (pop. = controls) (n=5) | 12.15 | 7.84 | 7.94 | 12.07 | 6.94 | 6.95 | 6.73 | 6.94 |

## Paired comparisons (model − reference; negative = model better)

| T_cal | Cohort | Model | Reference | Mean diff | 95 % CI | n |
| --- | --- | --- | --- | --- | --- | --- |
| 30 | Control | physical_individual | mean_offset | **+2.51** | **+0.36 to +4.77** | 16 |
| 30 | Control | physical_individual | mean_scaled | +1.38 | -0.73 to +3.57 | 16 |
| 30 | Control | physical_individual | physical_population | +0.46 | -2.18 to +3.03 | 16 |
| 30 | Control | mean_offset | mean_curve | **-2.18** | **-3.59 to -0.79** | 16 |
| 30 | Control | physical_individual_guarded | mean_offset | **+2.51** | **+0.36 to +4.77** | 16 |
| 30 | Control | physical_individual_guarded | mean_scaled | +1.38 | -0.73 to +3.57 | 16 |
| 30 | Control | physical_individual_guarded | physical_population | +0.46 | -2.18 to +3.03 | 16 |
| 30 | DM | physical_individual | mean_offset | **+18.27** | **+2.10 to +43.84** | 15 |
| 30 | DM | physical_individual | mean_scaled | **+17.79** | **+1.46 to +43.75** | 15 |
| 30 | DM | physical_individual | physical_population | **+17.07** | **+1.20 to +42.28** | 15 |
| 30 | DM | mean_offset | mean_curve | **-1.33** | **-2.44 to -0.31** | 15 |
| 30 | DM | physical_individual_guarded | mean_offset | **+2.98** | **+0.91 to +5.15** | 15 |
| 30 | DM | physical_individual_guarded | mean_scaled | **+2.50** | **+0.70 to +4.35** | 15 |
| 30 | DM | physical_individual_guarded | physical_population | +1.78 | -0.07 to +3.85 | 15 |
| 30 | DMOH | physical_individual | mean_offset | +0.07 | -2.39 to +2.47 | 5 |
| 30 | DMOH | physical_individual | mean_scaled | +0.40 | -2.03 to +3.33 | 5 |
| 30 | DMOH | physical_individual | physical_population | **-1.99** | **-3.48 to -0.87** | 5 |
| 30 | DMOH | mean_offset | mean_curve | -2.18 | -5.05 to +0.67 | 5 |
| 30 | DMOH | physical_individual_guarded | mean_offset | +0.07 | -2.39 to +2.47 | 5 |
| 30 | DMOH | physical_individual_guarded | mean_scaled | +0.40 | -2.03 to +3.33 | 5 |
| 30 | DMOH | physical_individual_guarded | physical_population | **-1.99** | **-3.48 to -0.87** | 5 |
| 30 | DM+DMOH | physical_individual | mean_offset | **+13.72** | **+1.34 to +32.99** | 20 |
| 30 | DM+DMOH | physical_individual | mean_scaled | **+13.44** | **+1.04 to +32.93** | 20 |
| 30 | DM+DMOH | physical_individual | physical_population | **+12.30** | **+0.23 to +31.37** | 20 |
| 30 | DM+DMOH | mean_offset | mean_curve | **-1.54** | **-2.66 to -0.49** | 20 |
| 30 | DM+DMOH | physical_individual_guarded | mean_offset | **+2.25** | **+0.53 to +4.12** | 20 |
| 30 | DM+DMOH | physical_individual_guarded | mean_scaled | **+1.97** | **+0.43 to +3.58** | 20 |
| 30 | DM+DMOH | physical_individual_guarded | physical_population | +0.83 | -0.73 to +2.57 | 20 |
| 60 | Control | physical_individual | mean_offset | **+7.61** | **+0.25 to +20.75** | 16 |
| 60 | Control | physical_individual | mean_scaled | +7.05 | -0.83 to +21.06 | 16 |
| 60 | Control | physical_individual | physical_population | +4.88 | -2.61 to +18.03 | 16 |
| 60 | Control | mean_offset | mean_curve | **-2.89** | **-4.43 to -1.48** | 16 |
| 60 | Control | physical_individual_guarded | mean_offset | **+1.44** | **+0.06 to +2.72** | 16 |
| 60 | Control | physical_individual_guarded | mean_scaled | +0.88 | -0.89 to +2.67 | 16 |
| 60 | Control | physical_individual_guarded | physical_population | -1.29 | -2.97 to +0.18 | 16 |
| 60 | DM | physical_individual | mean_offset | **+44962552881.95** | **+0.29 to +134887658639.65** | 15 |
| 60 | DM | physical_individual | mean_scaled | +44962552881.26 | -1.29 to +134887658640.02 | 15 |
| 60 | DM | physical_individual | physical_population | +44962552880.20 | -1.78 to +134887658637.34 | 15 |
| 60 | DM | mean_offset | mean_curve | **-1.86** | **-3.13 to -0.64** | 15 |
| 60 | DM | physical_individual_guarded | mean_offset | +1.08 | -0.23 to +2.70 | 15 |
| 60 | DM | physical_individual_guarded | mean_scaled | +0.39 | -1.45 to +2.58 | 15 |
| 60 | DM | physical_individual_guarded | physical_population | -0.67 | -2.53 to +1.72 | 15 |
| 60 | DMOH | physical_individual | mean_offset | +0.41 | -1.73 to +2.83 | 5 |
| 60 | DMOH | physical_individual | mean_scaled | -0.35 | -5.06 to +3.29 | 5 |
| 60 | DMOH | physical_individual | physical_population | -2.18 | -6.76 to +0.77 | 5 |
| 60 | DMOH | mean_offset | mean_curve | **-2.73** | **-5.74 to -0.35** | 5 |
| 60 | DMOH | physical_individual_guarded | mean_offset | +0.41 | -1.73 to +2.83 | 5 |
| 60 | DMOH | physical_individual_guarded | mean_scaled | -0.35 | -5.06 to +3.29 | 5 |
| 60 | DMOH | physical_individual_guarded | physical_population | -2.18 | -6.76 to +0.77 | 5 |
| 60 | DM+DMOH | physical_individual | mean_offset | **+33721914661.56** | **+0.23 to +101165743980.02** | 20 |
| 60 | DM+DMOH | physical_individual | mean_scaled | +33721914660.86 | -1.19 to +101165743980.07 | 20 |
| 60 | DM+DMOH | physical_individual | physical_population | +33721914659.60 | -1.97 to +101165743977.89 | 20 |
| 60 | DM+DMOH | mean_offset | mean_curve | **-2.08** | **-3.26 to -0.96** | 20 |
| 60 | DM+DMOH | physical_individual_guarded | mean_offset | +0.91 | -0.21 to +2.28 | 20 |
| 60 | DM+DMOH | physical_individual_guarded | mean_scaled | +0.21 | -1.59 to +2.12 | 20 |
| 60 | DM+DMOH | physical_individual_guarded | physical_population | -1.05 | -2.89 to +0.99 | 20 |
