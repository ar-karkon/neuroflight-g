# Experiment F: G-LOC-aware automatic recovery (`exp_f_recovery_v1`)

Copied from `docs/validation.md` (registration and results). Data: `summary.json`, `design.json`, `verification.json`, `runs.csv`, `cases.csv`.

## Results (`results/experiments/exp_f_recovery_v1/`)

The full run used 400 cases × 6 strategies, with no failed runs. A pipeline smoke test
had earlier been run on the first 8 cases of the same sample. It was used to check the
code, not to tune anything.

**Clarification of the registration.** The identified first-order fits had no
measurable dead time (θ ≈ 0), which would make the gain margin infinite. The margin
computation therefore adds the controller's own digital delay (1.5 steps at 120 Hz,
12.5 ms) to θ. The registration did not say how margins would be computed, so this
was decided here, before the Monte Carlo ran.

**F1, verification.**
- **Trim:** 15 of 16 grid points trim and hold level flight (|Δh| ≤ 12.3 ft in
  10 s, |Nz − 1| ≤ 0.006). The exception is 35 kft / 600 KCAS (about Mach 1.6), where
  trim fails.
- **Load limit:** with full aft stick, the model exceeds its own 9 g limit at
  6 of 15 points, up to **14.4 g** (600 KCAS at 25 kft). The JSBSim
  FCS limits stick authority, not load factor, so the model is unrealistic at high
  dynamic pressure. In the Monte Carlo, 86 of 400 unprotected
  flights peak above 9 g.
- **Roll:** peak roll rate with full aileron is 99–206 °/s.

**F2, identification and design.**

| Trim point | K (g/stick) | τ (s) | θ (s) | R² | Kr (°/s per aileron) | τr (s) | R² |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 15,000 ft, 400 KCAS | -7.80 | 0.279 | 0.000 | 0.90 | 183 | 0.064 | 0.979 |
| 15,000 ft, 550 KCAS | -11.28 | 0.205 | 0.000 | 0.84 | 192 | 0.026 | 0.991 |
| 25,000 ft, 400 KCAS | -8.49 | 0.234 | 0.000 | 0.84 | 191 | 0.046 | 0.995 |
| 25,000 ft, 550 KCAS | -14.21 | 0.215 | 0.000 | 0.88 | 198 | 0.023 | 0.995 |

Designed gains:
- PI on Nz: Kc = 0.1282, Ti = 0.279 s (λ = 0.279 s).
- P on bank: kφ = 0.0266 per degree.

Margins of the single gain set:

| Trim point | Nz PM (°) | Nz GM (dB) | Nz ωc (rad/s) | Roll PM (°) |
| --- | --- | --- | --- | --- |
| 15,000 ft, 400 KCAS | 87.4 | 30.9 | 3.58 | 67.1 |
| 15,000 ft, 550 KCAS | 93.5 | 25.1 | 6.44 | 74.8 |
| 25,000 ft, 400 KCAS | 92.0 | 28.7 | 4.29 | 69.6 |
| 25,000 ft, 550 KCAS | 90.3 | 23.5 | 8.04 | 75.5 |

All requirements are met (PM ≥ 45°, GM ≥ 6 dB, roll PM ≥ 60°). The first-order fits
explain 84–90 % (R²) of the Nz step responses, so the margins hold for these models,
not for the full nonlinear system.

**F3, Monte Carlo.** In the unprotected run (S0), the virtual pilot reached G-LOC in
288 of 400 cases.

| ID | Trigger | G-LOC rate | Prevented (of S0 G-LOC) | Unnecessary takeovers (of S0 non-G-LOC) | Ground impact | Altitude lost, median / p90 (ft) | Wings level (s, median) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S0 | none | 72.0 % | 0/288 (0.0 %; CI -0.0 %–1.3 %) | 0/112 | 87.2 % | — / — | — |
| S1 | population exposure index ≥ 0.5 | 10.8 % | 248/288 (86.1 %; CI 81.6 %–89.6 %) | 107/112 | 14.8 % | 2,731 / 10,883 | 1.7 |
| S1v1 | S1 with v1 controller | 10.8 % | 249/288 (86.5 %; CI 82.0 %–89.9 %) | 107/112 | 14.2 % | 2,703 / 10,815 | 1.95 |
| S2 | Nz ≥ 7.5 g | 42.2 % | 119/288 (41.3 %; CI 35.8 %–47.1 %) | 43/112 | 52.5 % | 3,858 / 10,594 | 1.8 |
| S3 | Nz ≥ 5 g for 3 s | 8.5 % | 256/288 (88.9 %; CI 84.7 %–92.0 %) | 92/112 | 15.8 % | 2,724 / 8,893 | 1.75 |
| S4 | G-LOC + 2 s (post-incapacitation) | 72.0 % | 0/288 (0.0 %; CI -0.0 %–1.3 %) | 0/112 | 46.0 % | 2,412 / 10,137 | 1.45 |

Decision rules:
- **HF1 not supported.** S1 prevented 86.1 % of G-LOC
  (95 % CI 81.6 %–89.6 %),
  below the 90 % threshold.
- **HF2 supported against S2, not against S3.**
  - S1 vs S2: S1 alone prevented 135 cases, S2 alone
    6 (exact McNemar p = 7.4e-33).
  - S1 vs S3: S1 alone 13, S3 alone
    21 (p = 0.23). There is no
    difference: a simple "5 g for 3 s" rule did as well as the exposure index, with
    fewer unnecessary takeovers (92 vs
    107 of 112).
- **HF3 not supported.** Among the 252 cases in which the
  unprotected aircraft hit the ground after G-LOC, recovery triggered 2 s after G-LOC
  (S4) still hit the ground in 87 (34.5 %).
  - After an unprotected G-LOC, the median time to ground impact was
    13.3 s.
  - In 52 of the 288 G-LOC cases, the
    aircraft hit the ground before the absolute incapacitation period (2014 Table 2)
    had ended.
- **HF4 not supported.** The designed controller lost a median
  50 ft more altitude than the hand-tuned v1 (n = 371,
  p = 4.4e-48). The difference is statistically reliable but small.
  - It reached wings level faster: 1.7 s vs
    1.95 s.
  - It prevented the same number of G-LOCs (248 vs 249).

**Post-hoc observations (exploratory, not registered).**
1. The 43 G-LOCs that S1 did not prevent occurred mainly in low-tolerance pilots
   (median z = −1.57, against 0.05 overall). The population trigger is late for them.
   This argues for individual calibration, which links to experiment A2.
2. Under S1, 59 cases hit the ground, 28 of them after G-LOC. The rest were mostly
   steep-bank entries from lower altitudes (median bank 119°, median start 15.7 kft).
   There, a recovery pull kept below the pilot's threshold cannot arrest the descent
   in time. **This is the central trade-off: protecting the pilot from G and protecting
   the aircraft from the ground pull in opposite directions.**
3. In S0, 97 of 112 cases without G-LOC also hit the ground. After the manoeuvre the
   scripted pilot releases the stick and never recovers, so S0's ground-impact rate is
   an artefact of the pilot model. "Unnecessary takeover" is defined against G-LOC
   only, and 95 % of these takeovers in fact prevented a later ground impact in this
   simulation.

**What F shows.** In a generic F-16 model, with a virtual pilot built from published
centrifuge statistics:
- G-aware takeover prevents most (86–89 %), but not ≥ 90 %, of simulated G-LOC;
- a pure instantaneous-g trigger is clearly worse;
- a time-at-g rule is as good as the exposure index;
- recovering only after G-LOC is often too late.

These results hold **under the model's own assumptions**: a shared truth model,
scripted pilots with no recovery skill, no anti-G suit or straining, and an F-16 model
that exceeds 9 g at high dynamic pressure.
