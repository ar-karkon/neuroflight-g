# Experiment E — live loop with FlightGear display stream (`exp_e_live_v1`)

Commit `c4a03f7227`, seed 1. Criteria are pre-registered in `docs/validation.md`.

| Scenario | L1 telemetry identical | L2 pacing | L3 display stream | L4 streaming = offline | Overall |
| --- | --- | --- | --- | --- | --- |
| level_cruise | pass | pass | pass | pass | pass |
| elevator_doublet | pass | pass | pass | pass | pass |
| aileron_doublet | pass | pass | pass | pass | pass |
| light_turbulence_cruise | pass | pass | pass | pass | pass |

## Measurements

| Scenario | Median lag [ms] | p99 lag [ms] | Max lag [ms] | Final drift [ms] | Packets | Rate [Hz] | Max attitude error [rad] | Max physiology diff [%-pt] |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| level_cruise | 0.13 | 1.13 | 4.15 | 0.15 | 3600 | 60.01 | 5.96e-08 | 5.0e-13 |
| elevator_doublet | 0.13 | 0.91 | 3.21 | 0.11 | 2400 | 60.01 | 5.96e-08 | 5.0e-10 |
| aileron_doublet | 0.15 | 0.82 | 2.52 | 0.13 | 2400 | 60.00 | 5.96e-08 | 5.0e-12 |
| light_turbulence_cruise | 0.14 | 0.62 | 4.33 | 0.15 | 3600 | 60.00 | 5.96e-08 | 5.0e-11 |

## L5 — causal live labels vs centred offline labels (reported)

| Scenario | `in_domain` agreement | `in_domain_strict` agreement | Strict fraction live | Strict fraction offline |
| --- | --- | --- | --- | --- |
| level_cruise | 100.0% | 100.0% | 100.0% | 100.0% |
| elevator_doublet | 97.2% | 98.9% | 12.9% | 11.7% |
| aileron_doublet | 100.0% | 100.0% | 100.0% | 100.0% |
| light_turbulence_cruise | 99.0% | 96.3% | 0.0% | 3.7% |

L6 (visual check in FlightGear): not run (FlightGear 2024.1 did not get past its loading screen on the evaluation host; see docs/validation.md).
