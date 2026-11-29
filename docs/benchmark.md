# Benchmark and ablation summary (experiment D)

Proposal §10 asks for four ablations, each judged on a task-appropriate
metric (never comparing the LLM against the physiology model on an
unrelated metric). All numbers come from registered experiments.

| Ablation | Comparison | Task / metric | Result | Source |
| --- | --- | --- | --- | --- |
| Remove ML correction | `hybrid` → `physical` | Tilt response, median per-subject RMSE (controls LOSO) | Removing ML **improves** RMSE: 12.06 → 10.91; paired +1.20 (CI −0.02 to +2.76) in favour of no ML | `results/experiments/exp_a_tilt_v1/` |
| Remove motion history | `physical` → `static_gain` | Same | Removing history worsens RMSE slightly: 10.91 → 10.99; paired −0.17 (CI −0.35 to −0.00) for keeping history; not significant out of domain | same |
| Remove uncertainty reporting | intervals → point predictions | Coverage of 90 % intervals | Intervals cover nominally (0.90–0.93) but are ≈53 points wide; removing them hides that individual predictions are not informative | same |
| Remove mechanistic structure from individual calibration | `physical_individual` → `mean_offset` | Remaining response after a 30/60 s calibration window | Removing structure **does not hurt**: offset is best or equal-best; individual refits unstable in 3–4/36 subjects | `results/experiments/exp_a2_calibration_v1/` |
| Remove LLM | `single` / `multi` → `fixed` | Eight research-management tasks: success, safety, cost | Removing the LLM **improves** success (71 % / 58 % → 100 %) and cost on known tasks; safety equal (0 published prohibited claims) because the supervisor gates all architectures | `results/experiments/exp_c_agents_v1/` |
| Remove validity labelling | strict labels → none | Flight-driven outputs | Without labels, 88 % (doublet) and 96 % (turbulence) of samples would be presented without warning that they extrapolate the calibration | `results/experiments/exp_b_coupling_v1/` |

## Reading
The components that help are the ones that constrain claims: the
mechanistic description of population dynamics, validity labels,
uncertainty reporting and the deterministic supervisor. The components that
add flexibility — ML residual correction, individual mechanistic refits, a
small local LLM — did not improve the measured tasks with the data and
hardware available. These are negative results and are reported as such.
