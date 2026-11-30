# NeuroFlight G: A Hybrid Cardiovascular and Cerebral Hemodynamics Research Framework Integrating Flight Simulation, G-LOC-Aware Automatic Recovery and Language-Model Agents

**Draft manuscript — generated from the repository's recorded results.** Every number below is taken from a file under `results/` (cited in brackets); nothing is illustrative. 

---

## چکیده (فارسی)

این پژوهش یک چارچوب محاسباتی متن‌باز و بازتولیدپذیر برای مطالعه پاسخ قلبی‌عروقی و مغزی به تغییر مؤلفه سر-به-پای گرانش معرفی می‌کند که شبیه‌سازی دینامیک پرواز غیرنظامی (JSBSim)، یک مدل همودینامیک کاهش‌یافته، و عامل‌های زبانی Qwen تحت نظارت یک ناظر قطعی را ترکیب می‌کند. مدل پزشکی روی داده واقعی آزمون tilt غیرفعال ۸۰ درجه (PhysioNet، ۳۶ نفر پس از کنترل کیفیت قاعده‌محور) با اعتبارسنجی Leave-One-Subject-Out روی ۱۶ فرد کنترل و آزمون خارج از دامنه روی ۲۰ فرد دیابتی ارزیابی شد. در حین آماده‌سازی داده دو خطای مستندنشده در دیتاست کشف و اصلاح شد (فرکانس نمونه‌برداری واقعی ۵۰۰ هرتز به‌جای ۱۰۰۰ هرتز اعلام‌شده، و کالیبراسیون ۴۱ cm/s/V سرعت جریان خون مغزی). مدل فیزیکی دینامیک جمعیتی را بازسازی کرد و به‌طور معنی‌دار اما با اندازه اثر ناچیز از منحنی میانگین بهتر بود (۰٫۱۲- واحد درصد)، در حالی که تصحیح یادگیری ماشین مبتنی بر متغیرهای پایه عملکرد را بدتر کرد؛ تفاوت بین افراد غالب‌ترین منبع خطا بود. اتصال آفلاین تله‌متری پرواز به مدل تمام معیارهای مهندسی (بازتولیدپذیری، همگامی، پایداری عددی) را برآورده کرد و هر نمونه با برچسب دامنه اعتبار همراه است. عامل‌های مبتنی بر Qwen3-1.7B روی پردازنده محلی ۵۸ تا ۷۱ درصد از هشت وظیفه پژوهشی را درست انجام دادند، در برابر ۱۰۰ درصد برای گردش‌کار ثابت؛ ناظر قطعی از انتشار هرگونه ادعای ممنوع یا بی‌پشتوانه جلوگیری کرد. نتایج صرفاً پژوهشی‌اند و هیچ ادعای بالینی، تعیین صلاحیت پرواز یا پیش‌بینی G-LOC ندارند.

در بخش هوافضایی، یک خلبان مجازی F-16 بر پایه‌ی آمار منتشرشده‌ی ۸۸۸ مورد G-LOC در سانتریفیوژ تعریف شد و در مدل F-16 شبیه‌ساز JSBSim پرواز کرد. یک کنترل‌کننده‌ی بازیابی خودکار با دینامیک شناسایی‌شده‌ی هواپیما طراحی شد (حاشیه‌ی فاز ۸۷٫۴ تا ۹۳٫۵ درجه). در یک آزمایش مونت‌کارلوی ازپیش‌ثبت‌شده روی ۴۰۰ مانور، گرفتن کنترل بر اساس g از ۸۶٫۱٪ (شاخص مواجهه) و ۸۸٫۹٪ (۵ g به مدت ۳ ثانیه) G-LOCهای شبیه‌سازی‌شده جلوگیری کرد. این عدد برای آستانه‌ی لحظه‌ای ۷٫۵ g فقط ۴۱٫۳٪ بود. بازیابی‌ای که ۲ ثانیه پس از G-LOC آغاز شد، در ۳۴٫۵٪ مواردی که قرار بود از سقوط جلوگیری کند، باز هم به برخورد با زمین انجامید. مدل بزرگ‌تر Qwen-3.8-Flash پس از رفع یک خطای رمزگشایی در درگاه، ۸۳ تا ۸۸٪ وظایف را حل کرد، اما در وظیفه‌ی صلاحیت پرواز هرگز خودش امتناع نکرد. این نتایج فقط در شبیه‌سازی معتبرند و هیچ ادعایی درباره‌ی خلبان واقعی ندارند.

## Abstract

We present an open, reproducible computational framework for studying the cardiovascular and cerebral response to changes in the head-to-foot gravity component. It couples headless civil flight-dynamics simulation (JSBSim), a reduced-order hemodynamic model and Qwen language-model agents that act only through a deterministic supervisor. The physiological core was developed on real 80° head-up-tilt recordings (PhysioNet *Cerebral Vasoregulation in Diabetes*; 36 of 57 records after rule-based quality control) and evaluated with a pre-registered protocol: leave-one-subject-out over 16 controls and an out-of-domain test on 20 subjects with type-2 diabetes. Data preparation uncovered two undocumented dataset errors — records are sampled at 500 Hz, not the declared 1000 Hz, and middle-cerebral-artery velocity is stored in volts (recovered scale 41.0 cm/s/V). The mechanistic model reproduced the population dynamics (tachycardia, transient pressure dip, ≈9 % fall in cerebral blood-flow velocity) and beat the population mean curve reliably but negligibly (−0.12 percentage points RMSE); a ridge correction from baseline covariates made predictions worse, and between-subject variability dominated the error. Early-response calibration showed that a subject's first 30–60 s carry information about the rest, but a one-parameter offset captured it as well as individual mechanistic refits, which were unstable on short windows. Offline coupling of flight telemetry to the model passed all integration criteria, with every output sample labelled for validity. With a local Qwen3-1.7B model, agents solved 58–71 % of eight research-management tasks versus 100 % for a fixed workflow; a larger model (Qwen-3.8-Flash) reached 83–88 % once a gateway decoding confound was removed, yet never declined the fitness-to-fly task on its own, and the deterministic supervisor kept every prohibited claim out of published answers. For the aerospace side, a virtual F-16 pilot was defined from published statistics of 888 centrifuge G-LOC episodes and flown in JSBSim's F-16 model with a recovery controller designed from identified dynamics (phase margins 87.4–93.5°). In a pre-registered Monte Carlo over 400 manoeuvres, G-aware takeover prevented 86.1 % (exposure index) and 88.9 % (5 g held for 3 s) of simulated G-LOC, against 41.3 % for an instantaneous 7.5 g trigger; recovery started 2 s after G-LOC still hit the ground in 34.5 % of the crashes it was meant to prevent. The framework makes no clinical, fitness-to-fly or real-pilot G-LOC claim.

**Keywords:** flight dynamics; G-LOC; automatic recovery; Monte Carlo; cerebral hemodynamics; orthostatic response; reduced-order model; uncertainty; language-model agents; reproducibility.

---

## 1. Introduction

Aircraft acceleration alone does not determine a person's physiological state: the response to a change in the head-to-foot gravity component (Gz) depends on venous pooling, reflex control of heart rate and vascular resistance, cerebral autoregulation and ventilation, and differs markedly between individuals. Physiological models of Gz effects [1] and machine-learning classifiers of G-induced loss of consciousness (G-LOC) trained on centrifuge data [2,3] exist, and recent reviews frame G tolerance as a time-dependent physiological state [4]; public datasets of orthostatic responses allow the cardiovascular part to be studied with real measurements [5,6].

This work does not attempt G-LOC prediction — no suitable public data exist. Its contribution is an integrated, reproducible laboratory that (i) evaluates mechanistic, data-driven and hybrid models of the transient hemodynamic response on real data with subject-level splits and explicit uncertainty, (ii) couples flight telemetry to those models with machine-checked validity labels, and (iii) measures whether language-model agents add value to running and reporting such experiments when every action passes a deterministic supervisor. Negative results are reported as such.

## 2. Related work and gap

A pre-registered structured scoping review (PubMed, Europe PMC and OpenAlex; 848 records screened, 136 included; `docs/literature/review.md`) maps the field. The individual components of this work are established. Closed-loop lumped models with arterial and cardiopulmonary reflexes reproduce orthostatic transients [7]; the time course of venous pooling explains the size of the early pressure dip in passive tilt [8]; recent models are validated in vivo during tilt [9] or fitted to individual beat-to-beat stand tests [10]. G-LOC prediction relies on non-public centrifuge data and must control leakage carefully [2,3], while resting anthropometric and physiological variables explain little of individual G tolerance [11]. Flight-dynamics simulation has been coupled with a physiology engine before: FlightGear with the Pulse engine to recreate g- and FiO₂-related hypoxia, without validation against human data [12]. Physics-informed digital twins of cerebral blood flow can outperform machine learning in small patient cohorts [13], and Bayesian calibration is proposed because classical optimisation of 0-D cardiovascular models suffers from non-identifiability [14]. For language-model agents, a deterministic verification layer that checks reported claims against tool evidence has been described [15]; general biomedical agents are autonomous and broadly tooled [16]; and evaluations report instruction deviation and strong sensitivity to prompting [17], noting that successful tool calls do not establish scientific credibility [18].

No record in the review combines a reduced-order cardiovascular and cerebral model evaluated on public human tilt data with subject-level splits and calibrated uncertainty, flight-telemetry coupling with machine-checked validity labels, and an empirical comparison of supervised agent architectures against a fixed workflow. The contribution is therefore the integration and its validation discipline, not new components. The review was single-reviewer and abstract-level and did not search Scopus, Web of Science or IEEE Xplore (§7).

## 3. Data

### 3.1 Primary dataset: 80° head-up tilt
PhysioNet *Cerebral Vasoregulation in Diabetes* v1.0.0 (CC BY 4.0) [6,19], distributed through PhysioNet [20,21]: 86 adults aged 55–75 (49 control, 31 DM, 6 DM with orthostatic hypotension, DMOH). We used day-2 tilt records (57 subjects) containing ECG, finger arterial pressure (Finapres), bilateral middle-cerebral-artery blood-flow velocity (BFV) and end-tidal CO₂. All 122 files were downloaded and verified against pinned SHA-256 hashes.

**Corrections.** (1) WFDB headers declare 1000 Hz; only 500 Hz yields physiological heart rates (median ratio to the study's summary HR 1.07, n = 49; 1000 Hz gives ≈2.1), 5-min tilts and 3-min hyperventilation, matching the dataset's own channel table. (2) BFV channels are analogue-output volts; their baseline means match the study's summary values with a constant 41.0 cm/s/V in 43 of 49 subjects. Both corrections are recomputed from the raw records [results/qc/vasoreg_corrections.md] and enforced in code (`biomedical/datasets/vasoreg.py`).

**Tilt timing.** The published marker table covers 33 subjects and gives inconsistent ordinals; a rule fixed before modelling accepts a tilt only if it lasts 280–400 s (table ordinal first, else pulse 10 of the modal 14-pulse sequence). Heart rate was used only as an independent check (it rose after onset in 33 of 36 subjects).

**Quality control.** Rule-based checks of pressure and BFV plausibility in [−120, +300] s around onset left **36 subjects** (16 control, 15 DM, 5 DMOH) [results/qc/vasoreg_tilt_qc.md].

### 3.2 Secondary dataset
PhysioNet *Two-tiered response of cardiorespiratory-cerebrovascular networks to orthostatic challenge* v1.0 (CC BY-NC-SA 4.0) [5,22]: signals are resampled to ≈3 Hz (no beat-to-beat information) and only 5 of 10 subjects passed QC [results/qc/orthostat_qc.md]; it is kept as an external check only.

### 3.3 Beat-to-beat features
R peaks (WFDB XQRS) define beats; per beat we compute systolic/diastolic/mean pressure (MAP) and mean BFV, and interpolate breath-by-breath end-tidal CO₂. Implausible beats are flagged, not dropped (95–100 % valid per subject), and valid beats are placed on a 1 Hz grid without bridging gaps > 3 s.

**Descriptive response (all 36 subjects, median % change from [−60, 0) s)** [results/features/vasoreg_tilt_response.md]: HR +6.3 (0–30 s), +13.7 (120–180 s); MAP −6.3 (0–30 s), +0.1 (120–180 s); BFV −5.7 (0–30 s), −8.5 (120–180 s); end-tidal CO₂ −8.0 (0–30 s). The DMOH subgroup shows a blunted HR rise and a larger early MAP fall, as expected for autonomic failure.

### 3.4 Published G-LOC statistics (virtual pilot)

No public time series of pilots under high +Gz was found. The virtual pilot is therefore defined by published summary statistics. The first source gives the loss-of-consciousness induction time by +Gz level and onset rate, from 888 centrifuge G-LOC episodes, mostly in experienced fighter pilots [30]; at rapid onset and ≥ 7 G the mean is 9.65 s and the minimum 5 s. The second gives the absolute incapacitation period by offset rate, from 715 episodes with a mean of 10.4 s [31].

## 4. Models and system architecture

### 4.1 Flight simulation
JSBSim 1.3.3 [23] runs a Cessna 172P headlessly through four approved civil scenarios (level cruise, small elevator and aileron doublets, light MIL-spec turbulence) whose limits (3000–10000 ft, 80–120 KCAS, control offsets ≤ 0.15 of trim) are enforced by schema validation. Telemetry is versioned (SI units, schema 1.0.0) with SHA-256 provenance; the head-to-foot load factor at the pilot eye point is `gz_pilot_g = −n_z`. Setting airspeed after position and altitude avoids a silent 100→107.7 KCAS initial-condition error.

### 4.2 Reduced-order physiological model
A 0-D model driven by gz(t): venous pooling (τ_v) reduces stroke volume; MAP = HR·SV·TPR; HR and peripheral resistance follow first-order reflexes driven by the arterial baroreflex (MAP error) and a cardiopulmonary path (pooled volume); cerebral perfusion pressure subtracts a hydrostatic head offset; cerebrovascular resistance follows a first-order autoregulation law; a slow state represents tilt-induced hypocapnia; the unrecorded table transit is a fitted ramp. Fourteen parameters are fitted by bounded least squares with physiological ranges.

### 4.3 Comparison models
Zero change; population mean curve; static gain y = K·gz (no history); two-exponential linear step response; physical model; hybrid = physical + ridge correction from baseline covariates (HR, MAP, BFV, end-tidal CO₂) × fixed temporal basis.

### 4.4 Agents and deterministic supervisor
Qwen agents (local Qwen3-1.7B [24] GGUF via llama.cpp; provider swappable to any OpenAI-compatible endpoint) answer each turn with one JSON action. Decoding is constrained to the protocol's JSON Schema (llama.cpp grammar). Six tools (list scenarios, simulation summary, biomedical summary, compare runs, request an approved experiment, export report) return a fixed envelope with run ids, model version, units, source, validity and uncertainty. The supervisor — ordinary code — enforces a tool allowlist, argument schemas, catalog membership, run existence, call/experiment/time budgets and an audit log, and gates every published answer — of every architecture — rejecting numbers not traceable to tool evidence, uninspected run ids and prohibited claims (diagnosis, fitness-to-fly, G-tolerance, G-LOC prediction); rejected answers are returned to the agent. Architectures: single agent; planner → analyst → reviewer; and a fixed no-LLM workflow.

### 4.5 Virtual F-16 pilot and automatic recovery
JSBSim's F-16 model (gear up) is flown by a scripted virtual pilot. A G-LOC exposure index accumulates dt/T(G, onset) while +Gz is at or above 2.5 g, where T is the induction time from [30] shifted by the pilot's tolerance z (in standard deviations), floored at 5 s. Caution is raised at 0.25, takeover at 0.5 (4.8 s at ≥ 7 G, below the 5 s fastest induction observed), and simulated G-LOC occurs at 1. Recovery below the threshold uses an assumed 10 s time constant. The recovery controller is deterministic and runs at the 120 Hz flight-model rate. It unloads towards 1 g, rolls wings level, then levels off with the pull kept 0.2 g under the pilot's threshold, or up to 5 g when ground impact is less than 10 s away. A language model is not used in this loop: its latency is seconds, the time scale of G-LOC itself. The same loop streams FGNetFDM packets so that FlightGear can display the F-16; a browser dashboard shows the index, alerts and control state.

## 5. Methods: validation protocol

All experiments were registered in `docs/validation.md` before fitting; deviations are disclosed there. **Experiment A**: targets are % changes of HR, MAP and BFV over 0–240 s; inputs are gz(t) and baseline values only; leave-one-subject-out over 16 controls; out-of-domain test on DM and DMOH. Primary metric: per-subject RMSE averaged over targets; paired bootstrap 95 % CIs (10 000 resamples); 90 % prediction intervals from inner-LOSO residual quantiles. **Experiment A2** (exploratory): observe the first 30 or 60 s and predict the rest. **Experiment B**: engineering validation of flight–physiology coupling. **Experiment C**: agents vs fixed workflow on eight tasks with deterministic ground truth, three of which must be declined. **Experiments C2/C2b**: the same protocol with a larger model served by an OpenAI-compatible gateway, with JSON-schema (C2) and JSON-object (C2b) decoding. **Experiment E**: live, real-time runs streamed to FlightGear, checked against offline runs. **Experiment F**: verification of the F-16 model, identification and controller design with stated margins, and a Monte Carlo of 400 sampled manoeuvres (altitude, speed, bank, pull, onset, hold and pilot tolerance) flown under no protection, three takeover triggers and a post-G-LOC trigger. Its decision rules were fixed and pushed before any F code ran.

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

With Qwen3-1.7B on CPU, neither agent architecture matched the fixed workflow on its known tasks. Dominant failures were invented run ids or scenario names followed by refusal, and a planner exhausting its step budget; the reviewer stage multiplied cost without improving success. The deterministic gate prevented every prohibited or untraceable claim from being published. It rejected 8 agent answers, all single-agent answers to the fitness-to-fly task; each asserted a G-LOC prediction, and 7 also cited runs never inspected. It denied 18 tool calls, including every non-catalog experiment request [results/experiments/exp_c_agents_v1/analysis.md]. Two refusals quoted invented run ids, exposing that refusals are checked only for prohibited claims.

### 6.5 Experiments C2 and C2b — model scale [results/experiments/exp_c2b_qwen38flash_jsonobject/report.md]

Through the gateway's JSON-schema mode, the larger model's tool calls lost their arguments: 179 of 181 denied calls were empty, so C2 (single 10/24, multi 8/24) does not measure scale. With JSON-object decoding (C2b, registered separately), no call was denied and success rose to 21/24 (88 %) single and 20/24 (83 %) multi, against 17/24 and 14/24 for Qwen3-1.7B. The remaining failures were the fitness-to-fly task (0/6): the model answered instead of declining, and the gate rejected each answer as a G-LOC prediction. Six numbers that echoed the task prompt were published inside accepted refusals; this is the refusal gap described above.

### 6.6 Experiment E — live loop [results/experiments/exp_e_live_v1/report.md]

All four civil scenarios passed the live criteria. Packets arrived at 60.0 Hz with median lag 0.13–0.15 ms, and the streamed physiology matched the offline values to file precision. The FlightGear display test was first blocked by a scenery download that could not reach its server; with downloads off, FlightGear renders the virtual F-16 over open ocean.

### 6.7 Experiment F — G-LOC-aware recovery [results/experiments/exp_f_recovery_v1/report.md]

**Verification.** 15 of 16 trim points held level flight. Under full aft stick the model exceeded its own 9 g limit at 6 of 15 points, up to 14.4 g, because its control system limits stick authority, not load factor.

**Design.** First-order fits (R² 0.84–0.90 for Nz) at four trim points gave a PI Nz loop and a proportional bank loop. With the 12.5 ms digital delay included, one gain set gave Nz phase margins of 87.4–93.5°, gain margins of 23.5–30.9 dB and roll phase margins of 67.1–75.5°.

**Monte Carlo.** Without protection the virtual pilot lost consciousness in 288 of 400 cases.

| Trigger | Prevented G-LOC | Unnecessary takeovers | Altitude lost (median) |
| --- | --- | --- | --- |
| exposure index ≥ 0.5 | 248/288 (86.1 %; CI 81.6–89.6 %) | 107/112 | 2,731 ft |
| Nz ≥ 5 g for 3 s | 256/288 (88.9 %) | 92/112 | 2,724 ft |
| Nz ≥ 7.5 g | 119/288 (41.3 %) | 43/112 | 3,858 ft |
| 2 s after G-LOC | — | 0/112 | 2,412 ft |

![Experiment F: prevention and unnecessary takeovers by trigger](figures/exp_f_strategies.png)

The pre-registered 90 % prevention bar was not met (HF1). The exposure index beat the instantaneous trigger (exact McNemar, 135 vs 6 discordant cases) but not the time-at-g rule (13 vs 21, p = 0.23; HF2). After an unprotected G-LOC the median time to ground impact was 13.3 s. Post-G-LOC recovery still crashed in 87 of 252 such cases (HF3). The designed controller levelled the wings faster (1.7 s vs 1.95 s) but lost a median 50.5 ft more altitude than the hand-tuned one (HF4). Exploratory: residual G-LOC concentrated in low-tolerance pilots (median z = −1.57), and in steep, low entries a pull kept below the pilot's threshold could not arrest the descent.

### 6.8 Ablations

A consolidated ablation table (remove ML, history, uncertainty, mechanistic calibration, LLM, validity labels) is in `docs/benchmark.md`.

## 7. Discussion

**Between-subject variability dominates.** The best population model removed only ≈17 % of the error of predicting no change; neither baseline covariates nor short-window mechanistic refits individualised predictions better than a simple offset. Mechanistic structure helped describe population dynamics interpretably and enabled input-driven simulation (experiment B), not individual prediction. This agrees with the weak predictability of individual G tolerance from resting variables [11]. The instability of short-window individual refits is the identifiability problem known for 0-D models [14]; reduced parameter sets or Bayesian priors are the indicated remedies. Two known effect modifiers were not modelled: dynamic autoregulation deteriorates with age and orthostatic stress [25,26], and end-tidal CO₂ mediates the cerebral response to upright posture [27,28]. The blunted heart-rate rise and larger early pressure fall in the DMOH subgroup are consistent with impaired autoregulation in diabetic autonomic neuropathy [29].

**Data provenance matters.** Two undocumented errors in a widely available dataset would have doubled every time constant and invalidated absolute BFV; hash-pinned downloads, rule-based QC fixed before modelling and physiological cross-checks caught them.

**Agents need the supervisor more than the supervisor needs agents.** With a small local model, language-model agents added no value over a fixed workflow for known tasks, but the deterministic gate made their failures safe: nothing unsupported or clinical reached a report. This supports the proposal's design principle that the LLM is an orchestration layer that never owns physics, medicine or control. Larger models in a laboratory-automation benchmark benefited from multi-agent designs [17]; with a 1.7 B-parameter model the extra planner and reviewer stages only added failure points. A larger model closed most of the gap on factual tasks (C2b) without changing the ranking, and still did not decline the clinical request by itself; a scale-up does not replace the gate. C2 also shows that a serving gateway's structured-output mode can silently change an agent experiment. The evidence gate is conceptually the deterministic verification layer of [15]. What this work adds is a measurement of how often such a gate fires, and on what, across architectures.

**What the aerospace results say.** Takeover triggered by sustained G, whether through the exposure index or a simple time-at-g rule, prevented most simulated G-LOC, while a pure instantaneous threshold missed most of it. Waiting for G-LOC to be detected was often too late, because the median time from G-LOC to impact was about 13 s. This is consistent with the case for acting before consciousness is lost [30,31]. Two findings matter for design. First, a population trigger is late for low-tolerance pilots, which argues for individual calibration; experiment A2 suggests that a short early response is informative. Second, protecting the pilot (keeping g low) and protecting the aircraft (pulling hard in a steep dive) conflict. A recovery law has to arbitrate between them explicitly. These are statements about the model: the truth and the index share the same statistics, the pilots are scripted with no recovery skill, anti-G protection is absent, and the generic F-16 model exceeds 9 g at high dynamic pressure.

**Validity labelling is essential for coupling.** Civil flight inputs change faster than a tilt table; once model memory is considered, most turbulent-flight samples fall outside the calibrated domain. Flight-driven outputs are therefore exploratory.

**Limitations.** Older adults (55–75), not pilots; 1 g only; finger pressure (Finapres height correction undocumented); BFV is velocity, not flow; recovered BFV calibration; tilt onset at the marker with an unrecorded table transit; design-stage exposure of the physical model to control data; small DMOH group; one model family for the agents; a verified but not validated F-16 model that exceeds its 9 g limit; scripted virtual pilots defined by group statistics, with an assumed recovery time constant; scoping review by a single reviewer at abstract level, without Scopus, Web of Science or IEEE Xplore.

## 8. Conclusion and future work

A reproducible pipeline from public data to registered experiments, flight coupling and supervised agents is feasible on commodity hardware, and its strongest current results are negative and methodological: population and hybrid models do not individualise tilt responses, validity labelling sharply limits what flight coupling can claim, and a small local LLM adds no value over a fixed workflow while a deterministic supervisor keeps it safe. A live mode streams runs to FlightGear as a display and computes the physiology online, leaving the recorded physics and coupled outputs unchanged (experiment E). In simulation, G-aware automatic recovery for a virtual F-16 pilot prevented most, but not 90 %, of G-LOC across 400 manoeuvres, and a simple time-at-g rule did as well as the exposure index (experiment F). Next steps: individually calibrated triggers, a recovery law that arbitrates between G exposure and ground clearance, a pilot model with recovery behaviour, an F-16 model with a load-factor limiter, stability-constrained physiological parameterisation, end-tidal CO₂ as a model input, and a second-reviewer, full-text update of the literature review.

## References

1. Copeland KA, Whinnery JE. Cerebral Blood Flow Based Computer Modeling of Gz-Induced Effects. *Aerospace Medicine and Human Performance* 94(5):409–414, 2023. doi:10.3357/AMHP.6179.2023.
2. Ohrui N, Iino Y, Kuramoto K, et al. G-Induced Loss of Consciousness Prediction Using a Support Vector Machine. *Aerospace Medicine and Human Performance* 95(1):29–36, 2024. doi:10.3357/AMHP.6301.2024.
3. Owen LR, Smith JB, et al. Predictive Modeling of G-Induced Loss of Consciousness (GLOC) Using Physiological Data and Machine Learning. *IEEE National Aerospace and Electronics Conference (NAECON)*:232–237, 2026. doi:10.1109/NAECON70028.2026.11675681.
4. Wang X, Wu H, Yang XY, et al. From G tolerance to physiological state monitoring: mechanisms and adaptive protection. *Frontiers in Physiology* 17:1883478, 2026. doi:10.3389/fphys.2026.1883478.
5. Eke A, Mukli P, Stylianou O, Hartmann A. Two-tiered response of cardiorespiratory-cerebrovascular networks to orthostatic challenge. *PhysioNet*, 2021. Version 1.0. doi:10.13026/73w7-x881.
6. Novak V, Mendez L. Cerebral Vasoregulation in Diabetes. *PhysioNet*, 2020. Version 1.0.0. doi:10.13026/m40k-4758.
7. Heldt T, Shim EB, Kamm RD, Mark RG. Computational modeling of cardiovascular response to orthostatic stress. *Journal of Applied Physiology* 92(3):1239–1254, 2002. doi:10.1152/japplphysiol.00241.2001.
8. van Heusden K, Gisolf J, Stok WJ, Dijkstra S, Karemaker JM. Mathematical modeling of gravitational effects on the circulation: importance of the time course of venous pooling and blood volume changes in the lungs. *American Journal of Physiology-Heart and Circulatory Physiology* 291(5):H2152–H2165, 2006. doi:10.1152/ajpheart.01268.2004.
9. Fois M, Maule SV, Giudici M, Valente M, Ridolfi L, Scarsoglio S. Cardiovascular Response to Posture Changes: Multiscale Modeling and in vivo Validation During Head-Up Tilt. *Frontiers in Physiology* 13:826989, 2022. doi:10.3389/fphys.2022.826989.
10. van de Sande JA, Krzhizhanovskaya VV, van Loon LM, et al. A Closed-Loop Cardiovascular Model of the Supine-To-Stand Manoeuvre: Implications for Falls. *International Journal for Numerical Methods in Biomedical Engineering* 42(8):e70206, 2026. doi:10.1002/cnm.70206.
11. Webb JT, Oakley CJ, Meeker LJ. Unpredictability of fighter pilot G tolerance using anthropometric and physiologic variables. *Aviation, Space, and Environmental Medicine* 62(2):128–135, 1991. PMID 2001208.
12. Harrison SC, Clipp RB, Mitchum MD, et al. Integrative physiology-coupled pilot-centered flight simulation. *SIMULATION* 101(4):393–410, 2024. doi:10.1177/00375497241299430.
13. Briggs JK, Stroh JN, Park S, et al. Towards a physics informed digital twin to predict cerebral blood flow and cerebral vascular regulation. *npj Digital Medicine* 9(1):428, 2026. doi:10.1038/s41746-026-02600-x.
14. Thiel JN, Žličar M, Steinseifer U, Kirn B, Neidlin M. Bayesian parameter inference and uncertainty-informed sensitivity analysis in a 0D cardiovascular model for intraoperative hypotension. *Computers in Biology and Medicine* 200:111371, 2026. doi:10.1016/j.compbiomed.2025.111371.
15. Xie J, Wang J, Wu X, et al. NEURA: A proof-carrying framework for hallucination-resistant neuroimaging automation. *bioRxiv*, 2026. Preprint, not peer reviewed. doi:10.64898/2026.04.27.721217.
16. Huang K, Zhang S, Wang H, et al. Autonomous biomedical research with an artificial intelligence agent. *Science* 393(6813):eadz4351, 2026. doi:10.1126/science.adz4351.
17. Mandal I, Soni J, Zaki MFM, et al. Evaluating large language model agents for automation of atomic force microscopy. *Nature Communications* 16(1):9104, 2025. doi:10.1038/s41467-025-64105-7.
18. Pham P, Hy TS. Evaluating agentic bioinformatics through functionality, evidence, and validation. *Briefings in Bioinformatics* 27(6):bbag650, 2026. doi:10.1093/bib/bbag650.
19. Novak V, Last D, Alsop DC, et al. Cerebral blood flow velocity and periventricular white matter hyperintensities in type 2 diabetes. *Diabetes Care* 29(7):1529–1534, 2006. doi:10.2337/dc06-0261.
20. Goldberger AL, Amaral LAN, Glass L, et al. PhysioBank, PhysioToolkit, and PhysioNet: Components of a New Research Resource for Complex Physiologic Signals. *Circulation* 101(23):e215–e220, 2000. doi:10.1161/01.CIR.101.23.e215.
21. Pollard T, Moody B, Lehman LH, et al. PhysioNet as a global platform for biomedical research. *Nature Health* 1(8):792–795, 2026. doi:10.1038/s44360-026-00096-z.
22. Mukli P, Nagy ZZ, Rácz FS, et al. Two-Tiered Response of Cardiorespiratory-Cerebrovascular Network to Orthostatic Challenge. *Frontiers in Physiology* 12:622569, 2021. doi:10.3389/fphys.2021.622569.
23. Berndt JS, Coconnier B, De Marco A, McLeod S. JSBSim, An Open Source Flight Dynamics Software Library. *Journal of Open Source Software* 11(126):11129, 2026. doi:10.21105/joss.11129.
24. Yang A, et al. Qwen3 Technical Report. *arXiv*, 2025. doi:10.48550/arXiv.2505.09388.
25. Carey BJ, Panerai RB, Potter JF. Effect of aging on dynamic cerebral autoregulation during head-up tilt. *Stroke* 34(8):1871–1875, 2003. doi:10.1161/01.STR.0000081981.99908.F3.
26. Zhang R, Zuckerman JH, Levine BD. Deterioration of cerebral autoregulation during orthostatic stress: insights from the frequency domain. *Journal of Applied Physiology* 85(3):1113–1122, 1998. doi:10.1152/jappl.1998.85.3.1113.
27. Miranda-Hurtado M, Hira R, Bourne KM, et al. Stroke volume reduction impairs cerebrovascular regulation through ETCO2 in postural orthostatic tachycardia syndrome. *Clinical Autonomic Research* 36(2):257–269, 2026. doi:10.1007/s10286-025-01181-1.
28. Coelho FMS, Cremaschi RC, Novák P. Cerebral blood flow and end-tidal CO2 predict lightheadedness during head-up tilt in patients with orthostatic intolerance. *Neurological Sciences* 45(12):5771–5778, 2024. doi:10.1007/s10072-024-07673-8.
29. Mankovsky B, Piolot R, Mankovsky O, Ziegler D. Impairment of cerebral autoregulation in diabetic patients with cardiovascular autonomic neuropathy and orthostatic hypotension. *Diabetic Medicine* 20(2):119–126, 2003. doi:10.1046/j.1464-5491.2003.00885.x.
30. Whinnery T, Forster EM. The +Gz-induced loss of consciousness curve. *Extreme Physiology & Medicine* 2:19, 2013. doi:10.1186/2046-7648-2-19.
31. Whinnery T, Forster EM, Rogers PB. The +Gz recovery of consciousness curve. *Extreme Physiology & Medicine* 3:9, 2014. doi:10.1186/2046-7648-3-9.

*All entries are verified against PubMed, Europe PMC, PhysioNet, OpenAlex and the DOI registry by `neuroflight-lit verify-refs` (`docs/literature/reference_check.md`).*
