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
