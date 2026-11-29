# Experiment A2 (exploratory) — `exp_a2_calibration_v1`

Commit `17f8393879`. RMSE of % change over [T_cal, 240) s, mean of HR, MAP, BFV; median over subjects. Lower is better.

`physical_individual_guarded` is a **post-hoc** variant (added after the registered run showed unstable individual fits): fits whose simulated response leaves ±60 % fall back to population parameters. Paired comparisons use means, which unstable fits dominate; medians are robust.

Guard at T_cal = 30 s: 3 of 36 individual fits rejected (S0099, S0105, S0131).
Guard at T_cal = 60 s: 4 of 36 individual fits rejected (S0098, S0099, S0105, S0131).

## T_cal = 30 s

| Cohort | mean_curve | mean_offset | mean_scaled | physical_population | physical_individual | physical_individual_l0.1 | physical_individual_l10 | physical_individual_guarded |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Control (LOSO pop.) (n=16) | 10.96 | 9.46 | 10.77 | 10.84 | 11.88 | 13.07 | 9.72 | 11.88 |
| DM (pop. = controls) (n=15) | 9.90 | 8.30 | 9.15 | 9.76 | 12.54 | 12.19 | 12.29 | 12.31 |
| DMOH (pop. = controls) (n=5) | 12.02 | 9.44 | 7.08 | 11.99 | 11.67 | 11.67 | 9.04 | 11.67 |

## T_cal = 60 s

| Cohort | mean_curve | mean_offset | mean_scaled | physical_population | physical_individual | physical_individual_l0.1 | physical_individual_l10 | physical_individual_guarded |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Control (LOSO pop.) (n=16) | 11.08 | 9.10 | 9.95 | 10.90 | 9.83 | 9.80 | 9.82 | 9.83 |
| DM (pop. = controls) (n=15) | 9.99 | 7.86 | 8.78 | 9.86 | 10.45 | 10.68 | 8.22 | 9.21 |
| DMOH (pop. = controls) (n=5) | 12.15 | 7.84 | 7.94 | 12.07 | 6.94 | 6.95 | 6.73 | 6.94 |

## Paired comparisons (model − reference; negative = model better)

| T_cal | Cohort | Model | Reference | Mean diff | 95 % CI | n |
| --- | --- | --- | --- | --- | --- | --- |
| 30 | Control | physical_individual | mean_offset | **+2.47** | **+0.31 to +4.71** | 16 |
| 30 | Control | physical_individual | mean_scaled | +1.33 | -0.75 to +3.50 | 16 |
| 30 | Control | physical_individual | physical_population | +0.42 | -2.25 to +3.01 | 16 |
| 30 | Control | mean_offset | mean_curve | **-2.18** | **-3.59 to -0.79** | 16 |
| 30 | Control | physical_individual_guarded | mean_offset | **+2.47** | **+0.31 to +4.71** | 16 |
| 30 | Control | physical_individual_guarded | mean_scaled | +1.33 | -0.75 to +3.50 | 16 |
| 30 | Control | physical_individual_guarded | physical_population | +0.42 | -2.25 to +3.01 | 16 |
| 30 | DM | physical_individual | mean_offset | **+19.30** | **+3.84 to +41.66** | 15 |
| 30 | DM | physical_individual | mean_scaled | **+18.81** | **+2.71 to +41.35** | 15 |
| 30 | DM | physical_individual | physical_population | **+18.09** | **+2.72 to +40.20** | 15 |
| 30 | DM | mean_offset | mean_curve | **-1.33** | **-2.44 to -0.31** | 15 |
| 30 | DM | physical_individual_guarded | mean_offset | **+3.10** | **+1.17 to +5.17** | 15 |
| 30 | DM | physical_individual_guarded | mean_scaled | **+2.61** | **+0.83 to +4.45** | 15 |
| 30 | DM | physical_individual_guarded | physical_population | **+1.89** | **+0.07 to +3.88** | 15 |
| 30 | DMOH | physical_individual | mean_offset | +0.07 | -2.39 to +2.47 | 5 |
| 30 | DMOH | physical_individual | mean_scaled | +0.40 | -2.03 to +3.33 | 5 |
| 30 | DMOH | physical_individual | physical_population | **-1.99** | **-3.48 to -0.87** | 5 |
| 30 | DMOH | mean_offset | mean_curve | -2.18 | -5.05 to +0.67 | 5 |
| 30 | DMOH | physical_individual_guarded | mean_offset | +0.07 | -2.39 to +2.47 | 5 |
| 30 | DMOH | physical_individual_guarded | mean_scaled | +0.40 | -2.03 to +3.33 | 5 |
| 30 | DMOH | physical_individual_guarded | physical_population | **-1.99** | **-3.48 to -0.87** | 5 |
| 30 | DM+DMOH | physical_individual | mean_offset | **+14.49** | **+2.65 to +31.29** | 20 |
| 30 | DM+DMOH | physical_individual | mean_scaled | **+14.21** | **+1.98 to +31.26** | 20 |
| 30 | DM+DMOH | physical_individual | physical_population | **+13.07** | **+1.31 to +29.73** | 20 |
| 30 | DM+DMOH | mean_offset | mean_curve | **-1.54** | **-2.66 to -0.49** | 20 |
| 30 | DM+DMOH | physical_individual_guarded | mean_offset | **+2.34** | **+0.68 to +4.14** | 20 |
| 30 | DM+DMOH | physical_individual_guarded | mean_scaled | **+2.06** | **+0.50 to +3.66** | 20 |
| 30 | DM+DMOH | physical_individual_guarded | physical_population | +0.92 | -0.62 to +2.61 | 20 |
| 60 | Control | physical_individual | mean_offset | **+7.42** | **+0.15 to +20.38** | 16 |
| 60 | Control | physical_individual | mean_scaled | +6.86 | -0.90 to +20.67 | 16 |
| 60 | Control | physical_individual | physical_population | +4.69 | -2.75 to +17.68 | 16 |
| 60 | Control | mean_offset | mean_curve | **-2.89** | **-4.43 to -1.48** | 16 |
| 60 | Control | physical_individual_guarded | mean_offset | +1.33 | -0.02 to +2.62 | 16 |
| 60 | Control | physical_individual_guarded | mean_scaled | +0.77 | -0.97 to +2.55 | 16 |
| 60 | Control | physical_individual_guarded | physical_population | -1.40 | -3.10 to +0.10 | 16 |
| 60 | DM | physical_individual | mean_offset | **+1655284720.66** | **+1.36 to +4965854147.45** | 15 |
| 60 | DM | physical_individual | mean_scaled | +1655284719.97 | -0.02 to +4965854147.55 | 15 |
| 60 | DM | physical_individual | physical_population | +1655284718.91 | -0.03 to +4965854145.04 | 15 |
| 60 | DM | mean_offset | mean_curve | **-1.86** | **-3.13 to -0.64** | 15 |
| 60 | DM | physical_individual_guarded | mean_offset | +1.21 | -0.14 to +2.84 | 15 |
| 60 | DM | physical_individual_guarded | mean_scaled | +0.52 | -1.36 to +2.71 | 15 |
| 60 | DM | physical_individual_guarded | physical_population | -0.54 | -2.43 to +1.81 | 15 |
| 60 | DMOH | physical_individual | mean_offset | +0.40 | -1.73 to +2.83 | 5 |
| 60 | DMOH | physical_individual | mean_scaled | -0.35 | -5.07 to +3.29 | 5 |
| 60 | DMOH | physical_individual | physical_population | -2.18 | -6.76 to +0.77 | 5 |
| 60 | DMOH | mean_offset | mean_curve | **-2.73** | **-5.74 to -0.35** | 5 |
| 60 | DMOH | physical_individual_guarded | mean_offset | +0.40 | -1.73 to +2.83 | 5 |
| 60 | DMOH | physical_individual_guarded | mean_scaled | -0.35 | -5.07 to +3.29 | 5 |
| 60 | DMOH | physical_individual_guarded | physical_population | -2.18 | -6.76 to +0.77 | 5 |
| 60 | DM+DMOH | physical_individual | mean_offset | **+1241463540.59** | **+1.03 to +3724390611.00** | 20 |
| 60 | DM+DMOH | physical_individual | mean_scaled | +1241463539.89 | -0.15 to +3724390611.03 | 20 |
| 60 | DM+DMOH | physical_individual | physical_population | +1241463538.64 | -0.75 to +3724390608.91 | 20 |
| 60 | DM+DMOH | mean_offset | mean_curve | **-2.08** | **-3.26 to -0.96** | 20 |
| 60 | DM+DMOH | physical_individual_guarded | mean_offset | +1.01 | -0.14 to +2.38 | 20 |
| 60 | DM+DMOH | physical_individual_guarded | mean_scaled | +0.31 | -1.51 to +2.21 | 20 |
| 60 | DM+DMOH | physical_individual_guarded | physical_population | -0.95 | -2.79 to +1.08 | 20 |
