# Experiment B — flight–physiology coupling (`exp_b_coupling_v1`)

Commit `210eace138`; model `tilt_physical_v1` (sha256 `8b50668be88d`). **All criteria passed: yes.**

| Scenario | Reproducible (telemetry / coupled) | Synchronised | Finite | Steady-state | In-domain (input / strict) | gz range [g] | HR % | MAP % | BFV % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| level_cruise | yes / yes | yes | yes | yes | 100.0% / 100.0% | 0.998–0.998 | -0.00 to +0.00 | +0.00 to +0.00 | +0.00 to +0.00 |
| elevator_doublet | yes / yes | yes | yes | — | 92.6% / 11.7% | 0.783–1.199 | -0.03 to +0.06 | -0.47 to +0.13 | -2.13 to +2.35 |
| aileron_doublet | yes / yes | yes | yes | — | 100.0% / 100.0% | 0.991–1.006 | -0.02 to +0.02 | -0.06 to +0.05 | -0.09 to +0.08 |
| light_turbulence_cruise | yes / yes | yes | yes | — | 96.8% / 3.7% | 0.932–1.062 | -0.05 to +0.04 | -0.17 to +0.20 | -0.75 to +0.64 |

Strict: input in domain *and* no out-of-domain input within the model's memory (3 x slowest time constant). Out-of-domain samples are model extrapolations (input rate or level beyond the tilt calibration) and carry no physiological validity. Output magnitudes are small because civil scenarios stay near 1 g.
