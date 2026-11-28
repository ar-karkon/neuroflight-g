# Architecture (implemented parts)

This file describes only what exists in code. The full proposal lives
outside the repository.

## Flight module (`src/neuroflight/flight/`) — Phase 1

```
approved_scenarios.toml ──▶ scenarios.py (Pydantic, hard limits)
                                   │
                                   ▼
                            runner.py ── JSBSim (headless) ──▶ results/runs/<run_id>/
                                                                  telemetry.csv
                                                                  metadata.json
                                   ▲
replay.py ◀── load_run() verifies schema version, columns, SHA-256
          └── resample() to the biomedical model's step size
```

- **Scenario gate.** Only scenarios in the packaged catalog can be run by id.
  Every scenario (catalog or test-constructed) is validated against fixed
  limits: approved aircraft only (`c172p`), 3000–10000 ft, 80–120 KCAS,
  surface inputs within ±0.15 of trim, duration ≤ 300 s, light turbulence at
  most. This is the base for the Phase 5 deterministic supervisor.
- **Telemetry contract.** `core/schema.py` fixes column names and SI units
  (schema 1.0.0). Downstream code never reads raw JSBSim properties.
- **Gz convention.** JSBSim's `n-pilot-z` is body-axis specific force at the
  eye point (≈ −1 g in level flight). `gz_pilot_g = −nz_pilot_g` gives the
  aerospace-medicine head-to-foot value (≈ +1 g in level flight).
- **Initial conditions.** Airspeed is set *after* position and altitude;
  otherwise JSBSim holds true airspeed and the requested KCAS is silently
  changed (seen as 107.7 instead of 100 KCAS before the fix).
- **Reproducibility.** Turbulence uses `simulation/randomseed`; identical
  scenario + seed + engine version gives a byte-identical `telemetry.csv`
  (tested by hash).
- **Quality report.** Each run records finiteness, time-base uniformity and a
  soft civil envelope check (CAS, bank, Gz). A run outside it is flagged
  invalid, not silently accepted.

## Physiology module (`src/neuroflight/biomedical/`) — phases 0–3

- `datasets/` — hash-pinned downloaders and loaders for two PhysioNet
  datasets; corrections (500 Hz, 41.0 cm/s/V) enforced in the loader.
- `qc.py`, `qc_vasoreg.py` — rule-based QC fixed before modelling.
- `beats.py`, `features_vasoreg.py` — beat-to-beat features on a 1 Hz grid
  with the hydrostatic input `gz_body_g` and a `tilted` flag.
- `hemodynamics.py` — reduced-order model (`simulate` for tilts,
  `simulate_series` for arbitrary inputs such as flight telemetry), bounded
  multi-start least squares with optional prior penalty.

## Models and experiments (`src/neuroflight/ml/`, `experiments/`)

- `ml/dataset.py` — experiment A curves from the registered config.
- `ml/models.py` — zero, mean curve, static gain, two-exponential, physical,
  hybrid (ridge residual on baseline covariates).
- `ml/evaluation.py` — LOSO, OOD, inner-LOSO intervals, paired bootstrap.
- `ml/calibration.py` — experiment A2.
- CLI `neuroflight-exp exp-a | exp-a2 | exp-b | exp-c | couple`.

## Coupling (`src/neuroflight/coupling/`) — phase 4

```
flight run (telemetry.csv, gz_pilot_g) ──▶ simulate_series(tilt_physical_v1)
                                         └▶ coupled.csv: hr/map/bfv %, in_domain, in_domain_strict
```
`configs/models/tilt_physical_v1.json` freezes the experiment-A parameters
and the validity envelope (0–0.985 g, max rate = 0.985/ramp_s, 240 s).

## Agents and supervisor (`src/neuroflight/agents/`, `supervisor/`) — phase 5

```
Qwen (llama.cpp / OpenAI-compatible) ── JSON action ──▶ Supervisor ──allow──▶ ResearchTools ──▶ ResearchStore
                                                          │ deny (reason)                         (flight runs +
                                                          └──────────────▶ back to the agent        coupled physiology)
```
The supervisor is the only path to any action: allowlist, schemas, catalog,
budgets, audit log (`audit.jsonl`), and report checks (numbers must be
traceable to tool evidence; no clinical, fitness-to-fly or G-LOC claims).
Agents never see raw human data.

## Dashboard (`dashboard/app.py`)

`streamlit run dashboard/app.py` — Flight, Cerebral, Agent and Benchmark labs
over recorded result files.
