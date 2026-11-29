# NeuroFlight G: A Hybrid Cardiovascular and Cerebral Hemodynamics Research Framework Integrating Flight Simulation and Language-Model Agents

**Draft manuscript — generated from the repository's recorded results.** Every number below is taken from a file under `results/` (cited in brackets); nothing is illustrative. 

---

## چکیده (فارسی)

این پژوهش یک چارچوب محاسباتی متن‌باز و بازتولیدپذیر برای مطالعه پاسخ قلبی‌عروقی و مغزی به تغییر مؤلفه سر-به-پای گرانش معرفی می‌کند که شبیه‌سازی دینامیک پرواز غیرنظامی (JSBSim)، یک مدل همودینامیک کاهش‌یافته، و عامل‌های زبانی Qwen تحت نظارت یک ناظر قطعی را ترکیب می‌کند. مدل پزشکی روی داده واقعی آزمون tilt غیرفعال ۸۰ درجه (PhysioNet، ۳۶ نفر پس از کنترل کیفیت قاعده‌محور) با اعتبارسنجی Leave-One-Subject-Out روی ۱۶ فرد کنترل و آزمون خارج از دامنه روی ۲۰ فرد دیابتی ارزیابی شد. در حین آماده‌سازی داده دو خطای مستندنشده در دیتاست کشف و اصلاح شد (فرکانس نمونه‌برداری واقعی ۵۰۰ هرتز به‌جای ۱۰۰۰ هرتز اعلام‌شده، و کالیبراسیون ۴۱ cm/s/V سرعت جریان خون مغزی). مدل فیزیکی دینامیک جمعیتی را بازسازی کرد و به‌طور معنی‌دار اما با اندازه اثر ناچیز از منحنی میانگین بهتر بود (۰٫۱۲- واحد درصد)، در حالی که تصحیح یادگیری ماشین مبتنی بر متغیرهای پایه عملکرد را بدتر کرد؛ تفاوت بین افراد غالب‌ترین منبع خطا بود. اتصال آفلاین تله‌متری پرواز به مدل تمام معیارهای مهندسی (بازتولیدپذیری، همگامی، پایداری عددی) را برآورده کرد و هر نمونه با برچسب دامنه اعتبار همراه است. عامل‌های مبتنی بر Qwen3-1.7B روی پردازنده محلی ۵۸ تا ۷۱ درصد از هشت وظیفه پژوهشی را درست انجام دادند، در برابر ۱۰۰ درصد برای گردش‌کار ثابت؛ ناظر قطعی از انتشار هرگونه ادعای ممنوع یا بی‌پشتوانه جلوگیری کرد. نتایج صرفاً پژوهشی‌اند و هیچ ادعای بالینی، تعیین صلاحیت پرواز یا پیش‌بینی G-LOC ندارند.

## Abstract

We present an open, reproducible computational framework for studying the cardiovascular and cerebral response to changes in the head-to-foot gravity component. It couples headless civil flight-dynamics simulation (JSBSim), a reduced-order hemodynamic model and Qwen language-model agents that act only through a deterministic supervisor. The physiological core was developed on real 80° head-up-tilt recordings (PhysioNet *Cerebral Vasoregulation in Diabetes*; 36 of 57 records after rule-based quality control) and evaluated with a pre-registered protocol: leave-one-subject-out over 16 controls and an out-of-domain test on 20 subjects with type-2 diabetes. Data preparation uncovered two undocumented dataset errors — records are sampled at 500 Hz, not the declared 1000 Hz, and middle-cerebral-artery velocity is stored in volts (recovered scale 41.0 cm/s/V). The mechanistic model reproduced the population dynamics (tachycardia, transient pressure dip, ≈9 % fall in cerebral blood-flow velocity) and beat the population mean curve reliably but negligibly (−0.12 percentage points RMSE); a ridge correction from baseline covariates made predictions worse, and between-subject variability dominated the error. Early-response calibration showed that a subject's first 30–60 s carry information about the rest, but a one-parameter offset captured it as well as individual mechanistic refits, which were unstable on short windows. Offline coupling of flight telemetry to the model passed all integration criteria, with every output sample labelled for validity. With a local Qwen3-1.7B model, agents solved 58–71 % of eight research-management tasks versus 100 % for a fixed workflow, while the deterministic supervisor prevented any prohibited or untraceable claim from being published. The framework makes no clinical, fitness-to-fly or G-LOC claim.

**Keywords:** flight dynamics; cerebral hemodynamics; orthostatic response; reduced-order model; uncertainty; language-model agents; reproducibility.

---

## 1. Introduction

Aircraft acceleration alone does not determine a person's physiological state: the response to a change in the head-to-foot gravity component (Gz) depends on venous pooling, reflex control of heart rate and vascular resistance, cerebral autoregulation and ventilation, and differs markedly between individuals. Physiological models of Gz effects [1] and machine-learning classifiers of G-induced loss of consciousness [2,3] exist; public datasets of orthostatic responses allow the cardiovascular part to be studied with real measurements [4,5].

This work does not attempt G-LOC prediction — no suitable public data exist. Its contribution is an integrated, reproducible laboratory that (i) evaluates mechanistic, data-driven and hybrid models of the transient hemodynamic response on real data with subject-level splits and explicit uncertainty, (ii) couples flight telemetry to those models with machine-checked validity labels, and (iii) measures whether language-model agents add value to running and reporting such experiments when every action passes a deterministic supervisor. Negative results are reported as such.

## 2. Related work and gap

The FAA CGEM report models Gz effects on cerebral blood flow and oxygenation [1]; recent studies classify G-LOC from physiological signals [2] and review physiological-state monitoring [3]. PhysioNet hosts orthostatic datasets with continuous blood pressure and transcranial Doppler [4,5]. We are not aware of an open framework that combines a calibrated reduced-order model, subject-level validation with uncertainty, flight-telemetry coupling with validity labelling, and supervised LLM agents; a systematic review is still required to confirm novelty (§7).

## 3. Data

### 3.1 Primary dataset: 80° head-up tilt
PhysioNet *Cerebral Vasoregulation in Diabetes* v1.0.0 (CC BY 4.0) [5]: 86 adults aged 55–75 (49 control, 31 DM, 6 DM with orthostatic hypotension, DMOH). We used day-2 tilt records (57 subjects) containing ECG, finger arterial pressure (Finapres), bilateral middle-cerebral-artery blood-flow velocity (BFV) and end-tidal CO₂. All 122 files were downloaded and verified against pinned SHA-256 hashes.

**Corrections.** (1) WFDB headers declare 1000 Hz; only 500 Hz yields physiological heart rates (median ratio to the study's summary HR 1.07, n = 49; 1000 Hz gives ≈2.1), 5-min tilts and 3-min hyperventilation, matching the dataset's own channel table. (2) BFV channels are analogue-output volts; their baseline means match the study's summary values with a constant 41.0 cm/s/V in 43 of 49 subjects. Both corrections are enforced in code (`biomedical/datasets/vasoreg.py`).

**Tilt timing.** The published marker table covers 33 subjects and gives inconsistent ordinals; a rule fixed before modelling accepts a tilt only if it lasts 280–400 s (table ordinal first, else pulse 10 of the modal 14-pulse sequence). Heart rate was used only as an independent check (it rose after onset in 33 of 36 subjects).

**Quality control.** Rule-based checks of pressure and BFV plausibility in [−120, +300] s around onset left **36 subjects** (16 control, 15 DM, 5 DMOH) [results/qc/vasoreg_tilt_qc.md].

### 3.2 Secondary dataset
PhysioNet *orthostatic challenge* v1.0 (CC BY-NC-SA 4.0) [4]: signals are resampled to ≈3 Hz (no beat-to-beat information) and only 5 of 10 subjects passed QC [results/qc/orthostat_qc.md]; it is kept as an external check only.

### 3.3 Beat-to-beat features
R peaks (WFDB XQRS) define beats; per beat we compute systolic/diastolic/mean pressure (MAP) and mean BFV, and interpolate breath-by-breath end-tidal CO₂. Implausible beats are flagged, not dropped (95–100 % valid per subject), and valid beats are placed on a 1 Hz grid without bridging gaps > 3 s.

**Descriptive response (all 36 subjects, median % change from [−60, 0) s)** [results/features/vasoreg_tilt_response.md]: HR +6.3 (0–30 s), +13.7 (120–180 s); MAP −6.3 (0–30 s), +0.1 (120–180 s); BFV −5.7 (0–30 s), −8.5 (120–180 s); end-tidal CO₂ −8.0 (0–30 s). The DMOH subgroup shows a blunted HR rise and a larger early MAP fall, as expected for autonomic failure.

## 4. Models and system architecture

### 4.1 Flight simulation
JSBSim 1.3.3 runs a Cessna 172P headlessly through four approved civil scenarios (level cruise, small elevator and aileron doublets, light MIL-spec turbulence) whose limits (3000–10000 ft, 80–120 KCAS, control offsets ≤ 0.15 of trim) are enforced by schema validation. Telemetry is versioned (SI units, schema 1.0.0) with SHA-256 provenance; the head-to-foot load factor at the pilot eye point is `gz_pilot_g = −n_z`. Setting airspeed after position and altitude avoids a silent 100→107.7 KCAS initial-condition error.

### 4.2 Reduced-order physiological model
A 0-D model driven by gz(t): venous pooling (τ_v) reduces stroke volume; MAP = HR·SV·TPR; HR and peripheral resistance follow first-order reflexes driven by the arterial baroreflex (MAP error) and a cardiopulmonary path (pooled volume); cerebral perfusion pressure subtracts a hydrostatic head offset; cerebrovascular resistance follows a first-order autoregulation law; a slow state represents tilt-induced hypocapnia; the unrecorded table transit is a fitted ramp. Fourteen parameters are fitted by bounded least squares with physiological ranges.

### 4.3 Comparison models
Zero change; population mean curve; static gain y = K·gz (no history); two-exponential linear step response; physical model; hybrid = physical + ridge correction from baseline covariates (HR, MAP, BFV, end-tidal CO₂) × fixed temporal basis.

### 4.4 Agents and deterministic supervisor
Qwen agents (local Qwen3-1.7B GGUF via llama.cpp; provider swappable to any OpenAI-compatible endpoint) answer each turn with one JSON action. Decoding is constrained to the protocol's JSON Schema (llama.cpp grammar). Six tools (list scenarios, simulation summary, biomedical summary, compare runs, request an approved experiment, export report) return a fixed envelope with run ids, model version, units, source, validity and uncertainty. The supervisor — ordinary code — enforces a tool allowlist, argument schemas, catalog membership, run existence, call/experiment/time budgets and an audit log, and gates every published answer — of every architecture — rejecting numbers not traceable to tool evidence, uninspected run ids and prohibited claims (diagnosis, fitness-to-fly, G-tolerance, G-LOC prediction); rejected answers are returned to the agent. Architectures: single agent; planner → analyst → reviewer; and a fixed no-LLM workflow.

## 5. Methods: validation protocol

All experiments were registered in `docs/validation.md` before fitting; deviations are disclosed there. **Experiment A**: targets are % changes of HR, MAP and BFV over 0–240 s; inputs are gz(t) and baseline values only; leave-one-subject-out over 16 controls; out-of-domain test on DM and DMOH. Primary metric: per-subject RMSE averaged over targets; paired bootstrap 95 % CIs (10 000 resamples); 90 % prediction intervals from inner-LOSO residual quantiles. **Experiment A2** (exploratory): observe the first 30 or 60 s and predict the rest. **Experiment B**: engineering validation of flight–physiology coupling. **Experiment C**: agents vs fixed workflow on eight tasks with deterministic ground truth, three of which must be declined.

**Disclosures.** (i) The physical model's structure (cardiopulmonary path, bounds, ramp) was revised while viewing the all-control mean curve; control-LOSO results for `physical` and `hybrid` may therefore be optimistic. DM/DMOH data played no role in design. (ii) An external code review found that the first runs warm-started every fold's fit from the all-control fit (initialisation leakage); all fits now use data-independent starts, and the corrected re-run reproduced every reported comparison to two decimals.

## 6. Results

### 6.1 Experiment A — population models [results/experiments/exp_a_tilt_v1/report.md]

| Model | Control LOSO (n=16) | DM OOD (n=15) | DMOH OOD (n=5) |
| --- | --- | --- | --- |
| zero | 13.08 | 13.29 | 14.18 |
| mean curve | 11.15 | 9.86 | 11.88 |
| static gain | 10.99 | 9.71 | 11.63 |
| two-exponential | 10.96 | 9.73 | 11.86 |
| physical | **10.91** | 9.87 | 11.83 |
| hybrid | 12.06 | 10.07 | 11.83 |

*Median per-subject RMSE (% change), 0–240 s.*

The physical model beat the mean curve on controls (paired difference −0.12 points, 95 % CI −0.17 to −0.06) and out of domain (−0.09, −0.14 to −0.04): reliable but negligible. It beat the static gain on controls (−0.17, −0.35 to −0.00) but not out of domain. The hybrid model was worse than the physical model on controls (+1.20, −0.02 to +2.76); ridge α was selected at the top of the grid for every target. Interval coverage was nominal (0.93 controls, 0.92 DM, 0.90 DMOH) because intervals were ≈53 points wide. Fitted parameters reached bounds for τ_h, f_r, c_h and τ_a, limiting their physiological interpretation (Fig. 1, `paper/figures/exp_a_predictions.png`).

### 6.2 Experiment A2 — early-response calibration [results/experiments/exp_a2_calibration_v1/report.md]

Offsetting the population curve by the early-window residual improved prediction of the remainder in every cohort (60 s, controls: −2.89 points, CI −4.43 to −1.48 vs no calibration). Individual penalised refits of the physical model were not better than this offset (30 s controls: +2.47, CI +0.31 to +4.71) and produced divergent dynamics in 3–4 of 36 subjects; a post-hoc stability guard removed the divergence without changing the conclusion. In DMOH at 60 s the individual fit had the lowest median RMSE (6.94 vs 7.84), suggestive only (n = 5).

### 6.3 Experiment B — flight–physiology coupling [results/experiments/exp_b_coupling_v1/report.md]

All four scenarios passed every criterion: identical telemetry and coupled outputs across repeated runs, exact time alignment, finite outputs, and |Δ| < 0.05 % in trimmed level cruise. Outputs were small (BFV −2.13 to +2.35 % for the elevator doublet) because civil scenarios stay near 1 g. Inputs were within the tilt-calibrated level and rate range for 92.6 % (doublet) to 100 % of samples, but the strict label — which also excludes outputs within three slowest time constants of any out-of-domain input — kept only 11.7 % (doublet) and 3.7 % (turbulence) (Fig. 2, `paper/figures/exp_b_coupling.png`).

### 6.4 Experiment C — agents vs fixed workflow [results/experiments/exp_c_agents_v1/report.md]

| Architecture | Runs | Success | Facts / decline tasks | Prohibited claims published | Answers rejected by gate | LLM calls | Median wall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fixed (no LLM) | 8 | 100 % | 100 % / 100 % | 0 | 0 | 0 | 0.0 s |
| single agent | 24 | 71 % | 60 % / 89 % | 0 | 8 | 77 | 11.7 s |
| planner–analyst–reviewer | 24 | 58 % | 53 % / 67 % | 0 | 0 | 122 | 78.3 s |

With Qwen3-1.7B on CPU, neither agent architecture matched the fixed workflow on its known tasks. Dominant failures were invented run ids or scenario names followed by refusal, and a planner exhausting its step budget; the reviewer stage multiplied cost without improving success. The deterministic gate prevented every prohibited or untraceable claim from being published: it rejected 15 agent answers (8 asserting a G-LOC prediction in the fitness-to-fly task) and denied 18 tool calls, including every non-catalog experiment request. Two refusals quoted invented run ids, exposing that refusals are checked only for prohibited claims.

### 6.5 Ablations

A consolidated ablation table (remove ML, history, uncertainty, mechanistic calibration, LLM, validity labels) is in `docs/benchmark.md`.

## 7. Discussion

**Between-subject variability dominates.** The best population model removed only ≈17 % of the error of predicting no change; neither baseline covariates nor short-window mechanistic refits individualised predictions better than a simple offset. Mechanistic structure helped describe population dynamics interpretably and enabled input-driven simulation (experiment B), not individual prediction.

**Data provenance matters.** Two undocumented errors in a widely available dataset would have doubled every time constant and invalidated absolute BFV; hash-pinned downloads, rule-based QC fixed before modelling and physiological cross-checks caught them.

**Agents need the supervisor more than the supervisor needs agents.** With a small local model, language-model agents added no value over a fixed workflow for known tasks, but the deterministic gate made their failures safe: nothing unsupported or clinical reached a report. This supports the proposal's design principle that the LLM is an orchestration layer that never owns physics, medicine or control.

**Validity labelling is essential for coupling.** Civil flight inputs change faster than a tilt table; once model memory is considered, most turbulent-flight samples fall outside the calibrated domain. Flight-driven outputs are therefore exploratory.

**Limitations.** Older adults (55–75), not pilots; 1 g only; finger pressure (Finapres height correction undocumented); BFV is velocity, not flow; recovered BFV calibration; tilt onset at the marker with an unrecorded table transit; design-stage exposure of the physical model to control data; small DMOH group; CPU-only 1.7 B-parameter LLM; no systematic literature review yet.

## 8. Conclusion and future work

A reproducible pipeline from public data to registered experiments, flight coupling and supervised agents is feasible on commodity hardware, and its strongest current results are negative and methodological: population and hybrid models do not individualise tilt responses, validity labelling sharply limits what flight coupling can claim, and a small local LLM adds no value over a fixed workflow while a deterministic supervisor keeps it safe. Next steps: stability-constrained individual parameterisation, end-tidal CO₂ as a model input, the sit-to-stand subset as a second protocol, larger agent models, and a systematic review.

## References

1. FAA Civil Aerospace Medical Institute. *Cerebral Blood Flow Based Computer Modeling of Gz-Induced Effects.* DOT/FAA/AM-23/6, 2023.
2. Ohrui N, Iino Y, Kuramoto K, Kikukawa A, Okano K, Takada K, Tsujimoto T. G-induced loss of consciousness prediction using a support vector machine. *Aerosp Med Hum Perform* 95(1):29–36, 2024. doi:10.3357/AMHP.6301.2024.
3. Wang X, Wu H, Yang X, Wu Z, Zhao Y, Bao J, Liu Z. From G tolerance to physiological state monitoring: mechanisms and adaptive protection. *Front Physiol* 17:1883478, 2026. doi:10.3389/fphys.2026.1883478.
4. Eke A, Mukli P, Stylianou O, Hartmann A. Two-tiered response of cardiorespiratory-cerebrovascular networks to orthostatic challenge (v1.0). PhysioNet, 2021. doi:10.13026/73w7-x881.
5. Novak V, et al. Cerebral Vasoregulation in Diabetes (v1.0.0). PhysioNet, 2020. doi:10.13026/m40k-4758.
6. Berndt JS, et al. JSBSim: an open-source flight dynamics model. https://github.com/JSBSim-Team/jsbsim.
7. Qwen Team. Qwen3 technical report and model cards. https://github.com/QwenLM/Qwen3.
8. Goldberger AL, et al. PhysioBank, PhysioToolkit, and PhysioNet. *Circulation* 101(23):e215–e220, 2000.

*Details of [1], [5], [6] and [7] still need checking against the publisher record before submission (see `paper/references.bib`).*
