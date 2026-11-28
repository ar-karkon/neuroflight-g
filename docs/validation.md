# Validation protocol

## Experiment A — tilt-response models (`exp_a_tilt_v1`)

**Registered 2026-11-29, before any model in this experiment was fitted.**
Configuration: `configs/experiments/exp_a_tilt.toml`. The descriptive group
summary of the same data (`results/features/`) had already been produced;
no model, metric or split had been computed.

### Question
Given only the hydrostatic input of an 80° head-up tilt and a subject's
pre-tilt baseline, how well can the time course of heart rate (HR), finger
mean arterial pressure (MAP) and mean MCA blood-flow velocity (BFV) be
predicted for an unseen subject? (Proposal RQ1–RQ3; 1 g only.)

### Data
36 subjects from the QC primary set (16 Control, 15 DM, 5 DMOH),
1 Hz beat-derived grids. Targets are % change from the subject's mean over
[−60, 0) s. Evaluation horizon: tilt onset to +240 s; samples after the
tilt-end marker are excluded (none fall inside the horizon). Missing grid
points (gaps > 3 s between valid beats) are excluded from losses and metrics.

### Inputs allowed at prediction time
`gz_body_g(t)` (0 before onset, sin 80° during tilt) and baseline values
(HR, MAP, BFV, end-tidal CO₂). No post-onset measurement of the test
subject is used. End-tidal CO₂ during tilt is *not* an input in this
experiment (it would not be available from flight telemetry).

### Models (in order of complexity)
| id | description | answers |
| --- | --- | --- |
| `zero` | no change from baseline | floor |
| `mean_curve` | mean % change curve of training subjects | population baseline |
| `static_gain` | y(t) = K·gz(t), instantaneous, no dynamics | RQ3 reference (no history) |
| `first_order` | per-variable two-exponential step response fitted to training mean | linear dynamics |
| `physical` | reduced-order ODE: hydrostatic venous pooling → stroke volume → MAP; baroreflex control of HR and peripheral resistance; cerebral perfusion pressure with hydrostatic head offset and first-order autoregulation → BFV. Population parameters fitted to training subjects | interpretable mechanism |
| `hybrid` | `physical` + ridge-regression residual correction from baseline covariates × fixed temporal basis (τ = 5, 30, 120 s); α chosen by inner LOSO | RQ1 |

All models are fitted only on training subjects of each fold.

### Splits
1. **Primary:** leave-one-subject-out over the 16 controls.
2. **Out-of-domain (RQ2):** fit on all 16 controls, evaluate once on DM
   (n = 15) and DMOH (n = 5). Population shift only; no diabetes
   classification.

### Metrics
- **Primary metric:** per-subject RMSE of % change over 0–240 s, averaged
  across the three targets; summarised as the median over subjects.
- Secondary: per-target RMSE; early-transient RMSE (0–30 s); OOD RMSE.
- **Model comparison:** paired per-subject differences in the primary
  metric, 95 % bootstrap CI over subjects (10 000 resamples, fixed seed).
  A model is called better only if the CI of the paired difference
  excludes 0.
- **Uncertainty (RQ2):** 90 % prediction intervals from inner-LOSO residual
  quantiles (per target and time step) of the training subjects; report
  empirical coverage and mean width for controls (LOSO) and for DM/DMOH.

### Hypotheses (may be rejected; negative results will be reported)
- H1: `hybrid` < `physical` < `mean_curve` in primary-metric RMSE on controls.
- H2: models with dynamics (`first_order`, `physical`) beat `static_gain`
  (motion history carries information beyond the instantaneous input).
- H3: 90 % intervals under-cover more on DMOH than on controls.

### What this experiment cannot show
Validity above 1 g, in pilots, under flight motion, or for G-LOC; any
clinical use. Finger MAP is not central pressure; BFV is velocity, not flow.

### Deviations and disclosures (added 2026-11-29, before the LOSO run)
Metrics, splits, targets, inputs and hypotheses are unchanged.

1. **Design-stage exposure of the physical model.** While implementing
   `physical`, its structure was revised after fitting it to the mean curve
   of all 16 controls: a cardiopulmonary-reflex path (HR and resistance
   driven by pooled volume) was added because the arterial baroreflex alone
   could not produce the observed early HR rise before the pressure fall;
   parameter bounds were narrowed to physiological ranges; and a
   table-transit ramp parameter (`ramp_s`, 0.5–15 s; transit time is not
   recorded) was added. Parameters are still refitted on training subjects
   only in every fold, but the *structure* was chosen with all controls in
   view, so control-LOSO results for `physical` and `hybrid` may be
   optimistic. DM and DMOH data were not used in any design decision; the
   out-of-domain results are free of this exposure.
2. **Hybrid inner loop.** α is selected by inner LOSO on the residuals of
   the physical model fitted to the whole training fold (the physical model
   is not refitted inside the inner loop).
3. **Interval calibration for out-of-domain cohorts** uses the controls'
   LOSO residuals (fit on all controls, so no further inner loop exists).
