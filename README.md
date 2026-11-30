<div align="center">

# NeuroFlight G

**Human Physiology Meets Flight Intelligence**

A research framework for coupled flight dynamics, cardiovascular and cerebral hemodynamics, and LLM-assisted simulation.

![Status](https://img.shields.io/badge/status-research%20proposal-orange)
![Platform](https://img.shields.io/badge/platform-Linux-blue)
![Language](https://img.shields.io/badge/language-Python%20%2F%20C%2B%2B-blue)

</div>

> **Project status:** Research prototype, all roadmap phases implemented at MVP level: flight baseline, verified physiological data pipeline, reduced-order and hybrid models with pre-registered evaluation (experiments A, A2), flight–physiology coupling with validity labels (B), supervised Qwen agents (C), ablations (D), dashboard, a pre-registered scoping review of 136 studies (`docs/literature/review.md`), a live mode that streams runs to FlightGear as a display while computing physiology online (`docs/flightgear.md`, experiment E), and a manuscript draft whose references are machine-verified and whose numbers are audited against recorded results (`docs/claims_audit.md`). Results are research findings on public data — mostly negative or methodological — and carry no clinical, fitness-to-fly or G-LOC prediction capability. See `docs/validation.md`.

## Overview

NeuroFlight G explores the interaction between aircraft motion and human cardiovascular regulation. Its proposed architecture combines a flight dynamics simulator, a computational model of circulation and cerebral perfusion, physics-informed machine learning, and large language model agents for research orchestration.

The central question is whether a hybrid physiological model can explain individual differences in responses to simulated acceleration and characterize uncertainty more effectively than acceleration-only baselines. A secondary question is whether tool-grounded language models can improve the reproducibility and interpretability of simulation-based research workflows.

The framework is intended for offline civilian aerospace medicine and biomedical engineering research, including orthostatic intolerance and simulated human–machine interaction. It is not intended for operational aircraft control, clinical diagnosis, fitness-to-fly decisions, or determining individual acceleration tolerance.

## Research objectives

- Couple simulated aircraft motion with a reduced-order cardiovascular and cerebrovascular model.
- Study transient physiological responses and individual variation using documented assumptions.
- Calibrate and evaluate physiological models against suitable public biomedical datasets.
- Investigate hybrid mechanistic and data-driven estimation with uncertainty quantification.
- Use Qwen-compatible agents to organize reproducible experiments, retrieve documented model information, and summarize numerical results.
- Publish transparent evaluation protocols and reproducible simulation artifacts, subject to data and software licensing requirements.

## Proposed architecture

```mermaid
flowchart TD
    A[Offline flight simulation: JSBSim] --> B[Recorded motion telemetry]
    B --> C[Cardiovascular model]
    C --> D[Cerebral hemodynamics model]
    E[Public biomedical datasets] --> F[Calibration and validation]
    F --> C
    F --> D
    D --> G[Biomedical ML and uncertainty analysis]
    G --> H[Research metrics and reports]
    I[Qwen research agent] --> J[Validated experiment tools]
    J --> A
    J --> H
    H --> I
```

The LLM is an orchestration and interpretation layer, not a physiological solver or an authoritative safety controller. Numerical outputs must originate from documented computational models; agent outputs are checked against structured schemas and independent deterministic validation.

## Planned research modules

| Module | Scope |
| --- | --- |
| Flight dynamics | Offline motion simulation and reproducible telemetry |
| Cardiovascular model | Reduced-order circulation and pressure regulation |
| Cerebral model | Research estimates of perfusion and oxygen delivery, where supported by data |
| Biomedical ML | Parameter estimation, model residuals, uncertainty and generalization |
| LLM agents | Tool-grounded experiment management and evidence-linked reporting |
| Evaluation | Baselines, ablations, participant-level splits and reproducibility checks |
| Visualization | Research dashboard for simulated motion and physiological time series |

## Scientific evaluation

The planned benchmark will distinguish physiological model validation from integrated simulation evaluation. Candidate comparisons include acceleration-only descriptive models, mechanistic models and hybrid mechanistic/ML models. The contribution of the LLM layer will be measured separately using tool validity, reporting accuracy, reproducibility and computational cost.

Evaluation will report errors on available physiological measurements, uncertainty calibration, sensitivity to model assumptions and generalization to held-out participants. All synthetic outputs will be explicitly labeled. Orthostatic-response datasets do not establish validity under elevated acceleration or provide sufficient evidence for G-induced loss-of-consciousness prediction.

## Ecosystem and upstream projects

These are candidate upstream dependencies, not bundled or integrated software. Their licenses, interfaces and compatibility will be reviewed before adoption.

| Project | Purpose | Source |
| --- | --- | --- |
| JSBSim | Flight dynamics | [Repository](https://github.com/JSBSim-Team/jsbsim) |
| FlightGear | Optional flight visualization | [Repository](https://gitlab.com/flightgear/flightgear) |
| svZeroDSolver | Reduced-order hemodynamics | [Repository](https://github.com/SimVascular/svZeroDSolver) |
| SimVascular | Cardiovascular modeling | [Repository](https://github.com/SimVascular/SimVascular) |
| Pulse Physiology Engine | Candidate physiological modeling engine | [Repository](https://gitlab.kitware.com/physiology/engine) |
| Qwen | Language model family | [Repository](https://github.com/QwenLM/Qwen3) |
| Qwen-Agent | Agent tooling | [Repository](https://github.com/QwenLM/Qwen-Agent) |
| NeuroKit2 | Biomedical signal processing | [Repository](https://github.com/neuropsychology/NeuroKit) |
| MNE-Python | Neurophysiological signal analysis | [Repository](https://github.com/mne-tools/mne-python) |
| PyTorch | Machine learning | [Repository](https://github.com/pytorch/pytorch) |
| SciPy | Numerical computing | [Repository](https://github.com/scipy/scipy) |

## Public research resources

- [PhysioNet: Cardiorespiratory-Cerebrovascular Response to Orthostatic Challenge](https://physionet.org/content/cardioresp-response-orthostat/1.0/) — candidate data for physiological model calibration and evaluation.
- [PhysioNet: Cerebral Vasoregulation in Diabetes](https://physionet.org/content/cerebral-vasoreg-diabetes/1.0.0/) — candidate data for investigating individual differences in vascular regulation.
- [FAA: Computational model of cerebral blood flow and oxygenation](https://rosap.ntl.bts.gov/view/dot/66373) — relevant background literature.
- [Iranian Aerospace Society Conference](https://aeroconf.ias.ir/fa/) — intended research dissemination venue, subject to submission and acceptance.

## Roadmap

- [x] Confirm dataset access and QC; initial literature screening (`docs/literature_matrix.md`) — systematic review still pending.
- [x] Establish an offline simulation and reproducibility baseline.
- [x] Implement and validate the reduced-order biomedical model (experiment A).
- [x] Evaluate hybrid ML estimation and uncertainty (experiments A, A2).
- [x] Integrate tool-grounded Qwen research agents behind a deterministic supervisor (experiment C).
- [x] Run controlled comparisons and ablation studies (`docs/benchmark.md`).
- [x] Research dashboard (`dashboard/app.py`) and manuscript draft (`paper/manuscript.md`).

## Reproducibility and responsible use

Implemented so far: flight-simulation baseline and the physiological data pipeline; see [`docs/architecture.md`](docs/architecture.md), [`docs/physiology.md`](docs/physiology.md), [`data/README.md`](data/README.md) and [`docs/limitations.md`](docs/limitations.md). No performance claims are made at this stage.

### Quick start (Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
neuroflight-fly --list               # approved civil scenarios
neuroflight-fly elevator_doublet     # writes results/runs/<run_id>/
pytest                               # unit + integration tests (data tests skip if not downloaded)
```

Virtual F-16 pilot with a G-LOC exposure monitor, automatic recovery and a live
dashboard (simulation only; see `docs/virtual_pilot.md`):

```bash
neuroflight-pilot run       # scenarios with auto-recovery off and on
neuroflight-pilot serve     # dashboard at http://127.0.0.1:8765/
```

Physiological data (licences must be accepted explicitly):

```bash
pip install -e ".[plot]"
neuroflight-data download vasoreg --accept-license    # CC BY 4.0, ~1.4 GB
neuroflight-data qc vasoreg
neuroflight-data features vasoreg
```

Each run directory contains `telemetry.csv` (SI units, schema in `src/neuroflight/core/schema.py`) and `metadata.json` (scenario, engine version, seed, git commit, SHA-256, quality report). Load it without the simulator via `neuroflight.flight.replay.load_run`. Human research requires appropriate ethical approval, consent, data governance and specialist oversight. No human acceleration exposure is proposed as part of the initial computational work.

## Licence and citation

Source code, configuration and documentation: **Apache License 2.0** (`LICENSE`, `NOTICE`).
Files derived from datasets keep their source licence (CC BY 4.0 or CC BY-NC-SA 4.0; see `NOTICE`).
Raw datasets and model weights are not redistributed; `scripts/reproduce.sh` fetches and verifies them.
Third-party software licences: `THIRD_PARTY_NOTICES.md`. Citation metadata: `CITATION.cff`.

---

<div align="center">

**NeuroFlight G** · Aerospace Medicine · Biomedical Engineering · Artificial Intelligence

</div>
