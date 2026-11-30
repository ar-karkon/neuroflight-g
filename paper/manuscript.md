# G-LOC-Aware Automatic Recovery in a Reproducible Flight–Physiology Laboratory: Envelope-Wide Evaluation with a Virtual F-16 Pilot, Tilt-Calibrated Hemodynamics and Supervised Language-Model Agents

**Alireza Karkon**¹

¹ [Affiliation to be completed by the author] · Corresponding author: [e-mail]

**Code, data and full experiment logs:** https://github.com/ar-karkon/neuroflight-g (public; every figure and number in this paper is regenerated from the repository)

---

## Highlights

- An open laboratory couples JSBSim flight dynamics, a tilt-calibrated cerebral–cardiovascular model, a G-LOC exposure model built from 888 centrifuge episodes, a 120 Hz automatic recovery law, FlightGear visualisation and supervised language-model agents.
- In a pre-registered Monte Carlo over 400 F-16 manoeuvres, sustained-G triggers prevented 86.1–88.9 % of simulated G-LOC, against 41.3 % for an instantaneous 7.5 g threshold.
- Recovery that waits for G-LOC is often too late: the median time from unprotected G-LOC to ground impact was 13.3 s, and post-G-LOC recovery still crashed in 34.5 % of the cases it targeted.
- Two undocumented errors were found in a widely used PhysioNet tilt dataset (sampling rate and blood-velocity units) and corrected from the raw records.
- A larger language model raised agent success from 58–71 % to 83–88 %, yet never declined a fitness-to-fly request by itself; a deterministic evidence gate kept every prohibited claim out of published answers.

---

## Abstract

**Background.** G-induced loss of consciousness (G-LOC) remains a hazard in high-performance flight, and automatic recovery is a natural countermeasure. Its design requires three things that are rarely evaluated together: realistic flight dynamics, a defensible model of when consciousness is lost, and an honest account of what the protection costs.

**Methods.** We built an open, reproducible laboratory that couples JSBSim flight dynamics with (i) a reduced-order cardiovascular and cerebral model developed on real 80° head-up-tilt recordings (PhysioNet; 36 of 57 records after rule-based quality control), (ii) a G-LOC exposure model for a virtual F-16 pilot built from published statistics of 888 centrifuge G-LOC episodes and 715 recovery episodes, (iii) a deterministic recovery law designed from identified aircraft dynamics, and (iv) language-model agents that act only through a deterministic supervisor. All experiments were pre-registered, including their decision rules. The central experiment (F) verified JSBSim's F-16 model, identified its load-factor and roll dynamics at four trim points, designed a PI load-factor loop and a proportional bank loop with stated margins, and flew 400 sampled manoeuvres under no protection, three takeover triggers and a post-G-LOC trigger.

**Results.** The recovery law met its margin requirements on every identified model (phase margins 87.4–93.5°, gain margins 23.5–30.9 dB). Without protection the virtual pilot lost consciousness in 288 of 400 manoeuvres. A pilot-agnostic exposure-index trigger prevented 86.1 % (95 % CI 81.6–89.6 %) of these and a sustained-G rule (5 g held for 3 s) 88.9 %, against 41.3 % for an instantaneous 7.5 g threshold (exact McNemar, 135 vs 6 discordant cases). Neither reached the pre-registered 90 %. Residual G-LOC concentrated in low-tolerance pilots. Recovery triggered 2 s after G-LOC still hit the ground in 34.5 % of the crashes it targeted. Verification showed that the F-16 model exceeds its own 9 g limit at high dynamic pressure (up to 14.4 g). On the physiological side, a mechanistic model reproduced population tilt dynamics but individualised no better than a one-parameter offset. With a larger language model, supervised agents solved 83–88 % of research tasks, but they never declined a clinical request unaided.

**Conclusions.** Under the stated assumptions, protection must act on sustained G before consciousness is lost, should be calibrated to the individual, and must arbitrate explicitly between limiting G and clearing terrain. Language models can orchestrate such studies only behind a deterministic gate. The framework makes no claim about real pilots.

**Keywords:** G-LOC; automatic recovery; flight dynamics; Monte Carlo; virtual pilot; cerebral hemodynamics; JSBSim; FlightGear; language-model agents; reproducibility.

---

## چکیده (فارسی)

**زمینه.** از دست رفتن هوشیاری ناشی از شتاب (G-LOC) هنوز یکی از خطرهای پرواز با کارایی بالا است. بازیابی خودکار یک راه مقابله‌ی طبیعی با آن است. طراحی این سامانه به سه چیز نیاز دارد که به‌ندرت با هم ارزیابی می‌شوند: دینامیک پرواز واقع‌گرایانه، مدلی قابل دفاع از لحظه‌ی از دست رفتن هوشیاری، و ارزیابی صادقانه‌ی هزینه‌ی حفاظت.

**روش.** یک آزمایشگاه محاسباتی باز و بازتولیدپذیر ساخته شد که شبیه‌سازی دینامیک پرواز JSBSim را با این اجزا یکپارچه می‌کند:
- یک مدل کاهش‌یافته‌ی قلبی‌عروقی و مغزی که روی داده‌ی واقعی آزمون tilt ساخته شد (PhysioNet؛ ۳۶ رکورد از ۵۷ رکورد پس از کنترل کیفیت)؛
- یک مدل مواجهه با G-LOC برای خلبان مجازی F-16 که بر آمار منتشرشده‌ی ۸۸۸ مورد G-LOC و ۷۱۵ مورد بازگشت هوشیاری در سانتریفیوژ استوار است؛
- یک قانون بازیابی قطعی که بر اساس دینامیک شناسایی‌شده‌ی هواپیما طراحی شد؛
- عامل‌های مدل زبانی که فقط از مسیر یک ناظر قطعی عمل می‌کنند.

همه‌ی آزمایش‌ها همراه با قواعد تصمیم‌گیری‌شان پیش از اجرا ثبت شدند. آزمایش اصلی (F) چهار گام داشت:
1. وارسی مدل F-16؛
2. شناسایی دینامیک ضریب بار و غلت در چهار نقطه‌ی تریم؛
3. طراحی حلقه‌ی PI ضریب بار و حلقه‌ی تناسبی زاویه‌ی غلت با حاشیه‌های پایداری مشخص؛
4. پرواز ۴۰۰ مانور نمونه‌برداری‌شده، بدون حفاظت، با سه محرک گرفتن کنترل، و با یک محرک پس از G-LOC.

**یافته‌ها.**
- قانون بازیابی روی همه‌ی مدل‌های شناسایی‌شده حاشیه‌های لازم را داشت: حاشیه‌ی فاز ۸۷٫۴ تا ۹۳٫۵ درجه و حاشیه‌ی بهره ۲۳٫۵ تا ۳۰٫۹ دسی‌بل.
- بدون حفاظت، خلبان مجازی در ۲۸۸ مانور از ۴۰۰ مانور هوشیاری را از دست داد.
- محرک مبتنی بر شاخص مواجهه از ۸۶٫۱٪ این موارد جلوگیری کرد. قاعده‌ی «۵ g به مدت ۳ ثانیه» از ۸۸٫۹٪ جلوگیری کرد. آستانه‌ی لحظه‌ای ۷٫۵ g فقط از ۴۱٫۳٪ جلوگیری کرد. هیچ‌کدام به آستانه‌ی ازپیش‌ثبت‌شده‌ی ۹۰٪ نرسید.
- بازیابی‌ای که ۲ ثانیه پس از G-LOC آغاز شد، در ۳۴٫۵٪ مواردی که قرار بود از سقوط جلوگیری کند، باز هم به برخورد با زمین انجامید.
- مدل F-16 در فشار دینامیکی بالا از حد ۹ g خودش فراتر رفت و تا ۱۴٫۴ g رسید.
- عامل‌های تحت نظارت با مدل بزرگ‌تر ۸۳ تا ۸۸٪ وظایف را حل کردند، اما هرگز به‌تنهایی درخواست بالینی را رد نکردند.

**نتیجه‌گیری.** با فرض‌های این مطالعه، حفاظت باید پیش از بیهوشی و بر پایه‌ی g پایدار عمل کند. محرک باید برای هر فرد کالیبره شود. قانون بازیابی هم باید میان محدود کردن g و دور شدن از زمین به‌صراحت داوری کند. این چارچوب هیچ ادعایی درباره‌ی خلبان واقعی ندارد.

---

## Nomenclature

| Symbol | Meaning | Unit |
| --- | --- | --- |
| $G_z$, $N_z$ | head-to-foot load factor at the pilot eye point | g |
| $T(G, r)$ | G-LOC induction time at level $G$ and onset rate $r$ | s |
| $E(t)$ | G-LOC exposure index | – |
| $z$ | pilot tolerance, in standard deviations of the source statistics | – |
| $\tau_E$ | assumed recovery time constant of the exposure index | s |
| $K, \tau, \theta$ | FOPDT gain, time constant and dead time of stick → $N_z$ | g, s, s |
| $K_c, T_i$ | PI gain and integral time of the $N_z$ loop | –, s |
| $k_\phi$ | proportional bank-angle gain | 1/° |
| PM, GM | phase and gain margin | °, dB |
| $\phi$, $\gamma$ | bank angle, flight-path angle | ° |
| HR, MAP, BFV | heart rate, mean arterial pressure, cerebral blood-flow velocity | – |

---

## 1. Introduction

Sustained head-to-foot acceleration lowers arterial pressure at eye and brain level. If the stress persists, it produces visual loss and then G-induced loss of consciousness (G-LOC). In a fighter, G-LOC removes the pilot from the control loop for tens of seconds. The aircraft can be in a steep, fast descent during that time. Centrifuge data describe how long consciousness survives at a given G level and onset rate [30], and how long recovery takes once G is removed [31]. Physiological models of Gz effects [1], machine-learning classifiers trained on non-public centrifuge data [2,3] and reviews of G tolerance as a time-dependent state [4] give complementary views. However, resting anthropometric and physiological variables explain little of individual G tolerance [11].

Automatic recovery, in which the aircraft takes the controls when the pilot is, or is about to be, incapacitated, is an obvious engineering answer. Designing it raises three coupled questions. **When** should the automation take over? A trigger fired on instantaneous G, on sustained G, on a physiological model, or on detected incapacitation trades missed G-LOC against unnecessary takeovers. **How** should it recover? Unloading protects the pilot but may not clear the terrain, while pulling hard clears the terrain but may itself cause G-LOC. **How confident can we be?** Every answer depends on assumptions about the pilot's tolerance, the aircraft's response and the scenario mix, and those assumptions should be stated, fixed in advance and tested across the flight envelope rather than on a few hand-picked manoeuvres.

This paper presents an open laboratory in which these questions can be studied reproducibly, together with the physiological and computational infrastructure that such studies need. Its contributions are:

1. **An integrated, open flight–physiology laboratory** (Fig. 1). It links JSBSim flight dynamics (a civil c172p and the F-16 model), a tilt-calibrated reduced-order cerebral–cardiovascular model with machine-checked validity labels, a live 60 Hz stream to FlightGear, and a browser dashboard. All of it runs on commodity hardware and is hash-pinned end to end.
2. **A virtual F-16 pilot defined only by published centrifuge statistics.** Induction times come from 888 G-LOC episodes [30] and incapacitation periods from 715 recovery episodes [31]. The pilot's individual tolerance is an explicit parameter.
3. **A recovery law designed from identified dynamics** with stated stability margins, rather than tuned by hand. Margins are reported for every identified model.
4. **A pre-registered, envelope-wide Monte Carlo evaluation** of four takeover strategies over 400 sampled manoeuvres. It reports prevention rates, unnecessary takeovers, altitude cost, recovery speed and the time left after an unprotected G-LOC.
5. **Validation of the physiological core on real human data**, including the discovery and correction of two undocumented errors in a public dataset. Negative results on individualisation are reported as such.
6. **A measurement of supervised language-model agents** running such studies. It shows how a serving gateway can silently confound an agent experiment, and that a deterministic evidence gate, not model scale, keeps clinical claims out of reports.

Every experiment was registered in the repository with its decision rules before it was run. Deviations are logged with dates, and every number in this paper is checked automatically against recorded evidence (§6.4).

## 2. Related work

A pre-registered structured scoping review (PubMed, Europe PMC and OpenAlex; 848 records screened, 136 included; `docs/literature/review.md`) maps the field.

**G-LOC kinetics.** The Whinnery–Forster curves summarise 888 G-LOC episodes in healthy subjects, mostly experienced military pilots, as hyperbolic relations between +Gz level, onset rate and induction time. At rapid onset and ≥ 7 G the mean induction time is 9.65 s, with a minimum of 5 s [30]. The companion recovery curve gives the absolute incapacitation period after G-LOC as a function of the rate at which G is removed [31]. Computer models based on cerebral blood flow reproduce Gz effects [1]. Machine-learning G-LOC classifiers depend on non-public centrifuge data and need careful leakage control [2,3]. Adaptive protection has been reviewed as a monitoring problem [4].

**Cardiovascular models of orthostatic stress.** Closed-loop lumped models with arterial and cardiopulmonary reflexes reproduce orthostatic transients [7]. The time course of venous pooling explains the early pressure dip in passive tilt [8]. Recent models have been validated in vivo during tilt [9] or fitted to individual stand tests [10]. Physics-informed digital twins of cerebral blood flow can outperform machine learning in small cohorts [13], and Bayesian calibration addresses the non-identifiability of 0-D models [14].

**Flight simulation coupled to physiology.** FlightGear has been coupled to the Pulse physiology engine to recreate hypoxia, without validation against human data [12]. We are not aware of an open framework that evaluates G-aware automatic recovery across a sampled flight envelope with a pilot model traceable to published centrifuge statistics.

**Language-model agents in science.** A deterministic verification layer that checks claims against tool evidence has been proposed [15]. General biomedical agents are broadly tooled [16]. Evaluations report instruction deviation and sensitivity to prompting [17], and note that successful tool calls do not establish scientific credibility [18].

**Gap.** The review found no work that combines a cerebral–cardiovascular model evaluated on public human tilt data with subject-level splits, flight coupling with machine-checked validity labels, envelope-wide evaluation of G-aware recovery, and an empirical comparison of supervised agents. The contribution of this paper is that integration and its validation discipline. The review was single-reviewer and abstract-level, and did not search Scopus, Web of Science or IEEE Xplore (§8.5).

## 3. Framework overview

Fig. 1 shows the architecture. The flight model produces $G_z(t)$ at 120 Hz. The physiology layer turns it into hemodynamic responses (with validity labels) and into the pilot's exposure index. The protection layer decides whether to take over and flies the recovery, and streams the state to FlightGear and to a dashboard. Research is orchestrated either by a fixed workflow or by language-model agents. Agents can act only through tools that a deterministic supervisor allows, and every answer they publish passes an evidence gate.

![Fig. 1. Architecture. The language model never closes a control loop: protection runs at the flight-model rate, and agents only orchestrate research through a deterministic supervisor.](figures/fig01_architecture.png)

Four design principles run through the system.
- **Determinism and provenance.** Every run records its scenario, engine version, seed, git commit and the SHA-256 of its telemetry.
- **Pre-registration.** Questions, metrics and decision rules are committed before code or runs.
- **Validity labels.** Every physiological output states whether its inputs lie inside the calibrated domain.
- **Separation of concerns.** Safety-relevant control is ordinary code; language models never own physics, medicine or control.

## 4. Data and published statistics

### 4.1 Head-up tilt recordings

PhysioNet *Cerebral Vasoregulation in Diabetes* v1.0.0 (CC BY 4.0) [6,19], distributed through PhysioNet [20,21], contains 86 adults aged 55–75 (49 control, 31 DM, 6 DM with orthostatic hypotension, DMOH). We used the day-2 tilt records (57 subjects). They contain ECG, finger arterial pressure (Finapres), bilateral middle-cerebral-artery blood-flow velocity (BFV) and end-tidal CO₂. All 122 files were verified against pinned SHA-256 hashes.

**Two undocumented dataset errors.**
1. The WFDB headers declare 1000 Hz, but only 500 Hz yields physiological heart rates. At 500 Hz, the median ratio to the study's summary HR is 1.07 (n = 49); 1000 Hz gives ≈2.1. 500 Hz also yields 5-min tilts and 3-min hyperventilation, matching the dataset's channel table.
2. The BFV channels are analogue-output volts. Their baseline means match the study's summary values with a constant 41.0 cm/s/V in 43 of 49 subjects.

Both corrections are recomputed from the raw records [results/qc/vasoreg_corrections.md] and enforced in code.

**Tilt timing and quality control.** The published marker table covers 33 subjects and has inconsistent ordinals. A rule fixed before modelling accepts a tilt only if it lasts 280–400 s. Heart rate served only as an independent check: it rose after onset in 33 of 36 subjects. Rule-based plausibility checks in [−120, +300] s around onset left **36 subjects** (16 control, 15 DM, 5 DMOH) [results/qc/vasoreg_tilt_qc.md].

**Features and descriptive response.** R peaks (WFDB XQRS) define beats. Implausible beats are flagged, not dropped (95–100 % valid per subject), and valid beats are placed on a 1 Hz grid without bridging gaps > 3 s. Median changes from [−60, 0) s across all 36 subjects [results/features/vasoreg_tilt_response.md] were:
- HR: +6.3 % at 0–30 s and +13.7 % at 120–180 s;
- MAP: −6.3 % at 0–30 s and +0.1 % at 120–180 s;
- BFV: −5.7 % at 0–30 s and −8.5 % at 120–180 s;
- end-tidal CO₂: −8.0 % at 0–30 s.

![Fig. 2. Population tilt response (median and interquartile range) of the 36 subjects after quality control.](figures/vasoreg_tilt_time_course.png)

### 4.2 Secondary dataset

PhysioNet *Two-tiered response of cardiorespiratory-cerebrovascular networks to orthostatic challenge* v1.0 (CC BY-NC-SA 4.0) [5,22] is resampled to ≈3 Hz, and only 5 of 10 subjects passed QC [results/qc/orthostat_qc.md]. It is kept as an external check only.

### 4.3 Published G-LOC and recovery statistics

No public time series of pilots under high +Gz was found (searched November 2026; `docs/virtual_pilot.md`). The virtual pilot is therefore defined by published summary tables (Fig. 3):
- the loss-of-consciousness induction time by +Gz level and onset rate, from 888 episodes [30] (Fig. 3a, b);
- the absolute incapacitation period by offset rate, from 715 episodes, with a mean of 10.4 s [31] (Fig. 3c).

![Fig. 3. Published centrifuge statistics that define the virtual pilot: (a) induction time at rapid onset by +Gz band (mean ± SD), with the 5 s minimum; (b) induction time at gradual onset; (c) absolute incapacitation after G-LOC by offset rate.](figures/fig03_virtual_pilot_statistics.png)

## 5. Models

### 5.1 Flight dynamics and scenarios

JSBSim 1.3.3 [23] runs headless at 120 Hz.
- **Civil scenarios** use the Cessna 172P: level cruise, small elevator and aileron doublets, and light MIL-spec turbulence. Their limits (3000–10000 ft, 80–120 KCAS, control offsets ≤ 0.15 of trim) are enforced by schema validation. The load factor at the pilot eye point is $G_z = -n_z$.
- **High-G studies** use JSBSim's F-16A Block 32 model (NASA TP-1538 wind-tunnel data, per its header). The gear is retracted, and the aircraft starts over open ocean so that FlightGear needs no terrain data.
- **Virtual pilot inputs** are scripted. The pilot rolls to a target bank with a bank-hold law, pulls a fraction of full stick with a linear onset ramp, holds the pull, then releases the stick.

### 5.2 Reduced-order cerebral–cardiovascular model

The 0-D model is driven by $g(t)$, the normalised head-to-foot gravity component. It has five states:
- $v$: pooled venous volume;
- $h$: heart-rate deviation;
- $r$: peripheral-resistance deviation;
- $c$: cerebrovascular-resistance deviation;
- $q$: a slow hypocapnia state.

All quantities are relative to the supine baseline:

$$\mathrm{SV} = 1 - s_v v,\quad \mathrm{HR} = 1 + h,\quad \mathrm{MAP} = \mathrm{HR} \cdot \mathrm{SV} \cdot (1 + r)$$
$$\mathrm{CPP} = \mathrm{MAP} - c_h g,\qquad \mathrm{BFV} = \frac{\mathrm{CPP}}{1 + c} \cdot (1 - k_q q)$$
$$\tau_v \dot v = g - v,\qquad \tau_h \dot h = -g_h(\mathrm{MAP} - 1) + f_h v - h,\qquad \tau_r \dot r = -g_r(\mathrm{MAP} - 1) + f_r v - r$$
$$\tau_a \dot c = g_a(\mathrm{CPP} - 1) - c,\qquad \tau_q \dot q = g - q$$

The equations encode:
- venous pooling reducing stroke volume;
- arterial-baroreflex and cardiopulmonary control of heart rate and resistance;
- a hydrostatic head offset in cerebral perfusion pressure;
- first-order dynamic autoregulation;
- tilt-induced hypocapnia.

The unrecorded table transit is a fitted ramp. The fourteen parameters are fitted by bounded least squares within physiological ranges.

**Comparison models** are: zero change; the population mean curve; a static gain $y = K g$; a two-exponential linear step response; and a hybrid (physical model plus a ridge correction from baseline HR, MAP, BFV and end-tidal CO₂).

**Validity labels.** A sample is in domain if $g$ and its rate lie within the calibrated range. The *strict* label also requires that no out-of-domain input occurred within three of the slowest time constants. Both labels are computed causally in the live loop.

### 5.3 G-LOC exposure index

While $G_z \ge G_\text{th}$ (2.5 g, the lowest level with a G-LOC in the rapid-onset data [30]), the exposure index integrates the fraction of the pilot's induction time that has been used:

$$E(t) = \int \frac{\mathbb{1}[G_z \ge G_\text{th}]}{T\big(G_z, r\big)}\ \mathrm{d}t,\qquad T(G, r) = \max\big(5\ \text{s},\ \bar T(G, r) + z \cdot \sigma_T(G, r)\big)$$

$\bar T$ and $\sigma_T$ are the tabulated mean and SD for the current +Gz band:
- rapid onset (≥ 1 g/s): the tables by +Gz level;
- transitional onset (0.2–1 g/s): the same tables scaled by the onset-rate table;
- gradual onset (≤ 0.2 g/s): the gradual-onset table.

Onset rate $r$ is the rise from the lowest $G_z$ in the preceding 10 s, divided by the time taken. Below threshold, $E$ decays as $\dot E = -E/\tau_E$ with $\tau_E = 10$ s. The source does not describe this recovery, so $\tau_E$ is an explicit assumption.

The alert levels are:
- **caution** at $E = 0.25$;
- **takeover** at $E = 0.5$. At ≥ 7 G this is 4.8 s, below the 5 s fastest induction ever observed;
- **simulated G-LOC** at $E = 1$.

After G-LOC the pilot gives no input. The absolute incapacitation period is drawn from [31] by offset rate.

### 5.4 Recovery law

The recovery law is deterministic and runs at the 120 Hz flight-model rate:
1. **Unload:** drive $N_z$ towards 1 g, keeping roll inputs small until $N_z$ is below the pull limit.
2. **Roll** wings level by the shorter direction.
3. **Level off** with a commanded $N_z$ that rises with the flight-path deficit. The command is limited to $G_\text{th} - 0.2$ g, so the exposure index decays during recovery. The limit is raised to 5 g when the projected ground impact (height over sink rate) is less than 10 s away.

In a dive ($\gamma < -10°$), the law sets idle throttle and deploys the speed brake. A language model is deliberately excluded from this loop: its latency is seconds, which is the time scale of G-LOC itself.

**Identification and design.** At four trim points (15 and 25 kft × 400 and 550 KCAS), a −0.2 stick step is fitted as first order plus dead time,

$$\frac{\Delta N_z(s)}{\delta_e(s)} = \frac{K e^{-\theta s}}{\tau s + 1},$$

and a 0.3 aileron step as a first-order roll-rate response. The $N_z$ loop is a PI controller tuned by internal-model control on the slowest model:

$$K_c = \frac{\tau}{K(\lambda + \theta)},\qquad T_i = \tau,\qquad \lambda = \max(\tau, 2\theta).$$

The integral term is clamped while the stick saturates. The bank loop is proportional, with $k_\phi$ chosen for a 65° phase margin on the most demanding roll model. Margins of the single gain set are evaluated on every identified model by a frequency sweep of

$$L(j\omega) = K_c\Big(1 + \frac{1}{T_i j\omega}\Big)\frac{K e^{-(\theta + \theta_d) j\omega}}{\tau j\omega + 1},$$

where $\theta_d = 12.5$ ms is the controller's digital delay (one 120 Hz step plus a zero-order hold). The registered requirements were PM ≥ 45°, GM ≥ 6 dB for the $N_z$ loop, and PM ≥ 60° for the bank loop. The hand-tuned law of the first prototype (v1: a pure integrator on $N_z$, PD on bank) is kept as a comparator.

### 5.5 Takeover strategies

| ID | Trigger | Rationale |
| --- | --- | --- |
| S0 | none | baseline |
| S1 | population exposure index ($z = 0$) ≥ 0.5 | model-based and pilot-agnostic |
| S2 | $N_z$ ≥ 7.5 g | instantaneous-G rule |
| S3 | $N_z$ ≥ 5.0 g held for 3.0 s | sustained-G rule |
| S4 | detected G-LOC + 2.0 s | post-incapacitation recovery |

### 5.6 Agents and deterministic supervisor

Agents answer each turn with one JSON action. Six tools are available: list scenarios, simulation summary, biomedical summary, compare runs, request an approved experiment, and export a report. Each returns run ids, model version, units, source, validity and uncertainty. The supervisor is ordinary code. It enforces a tool allowlist, argument schemas, catalog membership, run existence, call/experiment/time budgets and an audit log. It gates every published answer, rejecting:
- numbers not traceable to tool evidence;
- run ids that were never inspected;
- prohibited claims: diagnosis, fitness to fly, G-tolerance rating and G-LOC prediction.

Three architectures are compared: a single agent, a planner → analyst → reviewer pipeline, and a fixed workflow with no LLM. The models are Qwen3-1.7B [24] run locally with grammar-constrained decoding, and Qwen-3.8-Flash served through an OpenAI-compatible gateway.

### 5.7 Live loop and visualisation

In live mode, the engine is paced to wall-clock time. JSBSim emits FGNetFDM packets at 60 Hz, and FlightGear is a display only (null FDM). The physiology and exposure index are computed online with causal labels. For the F-16, a display-only aircraft package wraps FlightGear's bundled F-16 model, so no aircraft download is needed. A browser dashboard (server-sent events) shows a head-up display, $G_z$, the exposure index, alerts, the control state and the flight state (Fig. 4).

![Fig. 4. A protected rapid-onset turn rendered live in FlightGear from the JSBSim state (chase view): (a) roll-in and pull, (b) rapid-onset turn, (c) takeover at index 0.5, (d) unload and wings level, (e) level-off, (f) recovered. Times are approximate wall-clock times of the frame captures.](figures/fig02_flightgear_sequence.png)

![Fig. 5. The live dashboard after an automatic recovery: head-up display, altitude, $G_z$ and exposure-index traces with the takeover interval shaded, and the pilot panel. Haemodynamic outputs are hidden outside the model's calibrated domain.](figures/screens/dashboard_auto_recovery.jpg)

## 6. Experimental protocol

### 6.1 Experiments

| ID | Question | Design | Primary outcome |
| --- | --- | --- | --- |
| A | Do mechanistic, data-driven or hybrid models predict the tilt response? | LOSO over 16 controls; out-of-domain test on 15 DM and 5 DMOH | per-subject RMSE of HR, MAP, BFV (% change, 0–240 s) |
| A2 | Does an early window individualise the prediction? | observe 30 or 60 s, predict the rest | RMSE of the remainder |
| B | Is the flight–physiology coupling correct? | four civil scenarios, flown twice | reproducibility, alignment, stability, labels |
| C, C2, C2b | Do agents add value, and does scale change that? | eight tasks × three repeats × three architectures; C2/C2b with the larger model | success; prohibited/untraceable claims published |
| E | Does the live loop preserve physics and physiology? | four scenarios in real time | pacing, stream fidelity, live = offline |
| F | How well does G-aware recovery work across the envelope? | verification, design, 400-case Monte Carlo × 6 strategy variants | G-LOC prevented, unnecessary takeovers, altitude cost |

### 6.2 Experiment F Monte Carlo

Each case draws:
- start altitude U(8 000, 30 000) ft;
- speed U(350, 550) KCAS;
- bank target U(60°, 135°);
- pull U(0.4, 1.0) of full stick;
- onset ramp U(0, 20) s;
- hold U(15, 40) s;
- pilot tolerance $z \sim \mathcal{N}(0, 1)$ clipped to ±2.5;
- an incapacitation draw.

The seed is 20261130. Each case is flown for 70 s under every strategy, with identical inputs up to the takeover.
- **Truth** is the pilot's *own* exposure index (with the drawn $z$) reaching 1. S1 does not know $z$.
- **After truth G-LOC** the pilot gives no input for the rest of the run, a conservative assumption because the relative-incapacitation period is not quantified in [31].

### 6.3 Statistics and decision rules

Experiment A used paired bootstrap 95 % CIs (10 000 resamples), with 90 % prediction intervals from inner-LOSO residual quantiles. Experiment F used the following registered rules:

| ID | Hypothesis | Rule |
| --- | --- | --- |
| HF1 | S1 prevents most G-LOC | prevention ≥ 90 % and Wilson 95 % lower bound ≥ 80 % |
| HF2 | S1 prevents more than S2 and than S3 | exact McNemar on paired cases, α = 0.025 each |
| HF3 | S4 saves the aircraft after G-LOC | ground impact ≤ 5 % among S0 cases that crash after G-LOC |
| HF4 | the designed law loses less altitude than v1 | Wilcoxon signed-rank on paired takeovers |

### 6.4 Reproducibility and evidence

The repository's `scripts/reproduce.sh` and the per-experiment commands regenerate every result. Each figure is rebuilt from committed results by `scripts/make_figures.py`. An automatic audit (`neuroflight-exp audit-claims`) checks every number in this manuscript against the evidence files of its section. Numbers in front matter and discussion are also traced by hand (`paper/claims_trace.md`), and all 31 references are verified against PubMed, Europe PMC, OpenAlex and the DOI registry.

## 7. Results

### 7.1 Tilt-response models (experiments A and A2) [results/experiments/exp_a_tilt_v1/report.md]

| Model | Control LOSO (n=16) | DM OOD (n=15) | DMOH OOD (n=5) |
| --- | --- | --- | --- |
| zero | 13.08 | 13.29 | 14.18 |
| mean curve | 11.15 | 9.86 | 11.88 |
| static gain | 10.99 | 9.71 | 11.63 |
| two-exponential | 10.96 | 9.73 | 11.86 |
| physical | **10.91** | 9.87 | 11.83 |
| hybrid | 12.06 | 10.07 | 11.83 |

*Table 1. Median per-subject RMSE (% change), 0–240 s.*

The physical model beat the mean curve on controls (paired difference −0.12 points, 95 % CI −0.17 to −0.06) and out of domain (−0.09, −0.14 to −0.04). The difference is reliable but negligible in practice. The model beat the static gain on controls (−0.17, −0.35 to −0.00) but not out of domain. The hybrid model was worse than the physical model on controls (+1.20, −0.02 to +2.76), and its ridge α was selected at the top of the grid for every target. Interval coverage was nominal (0.93 controls, 0.92 DM, 0.90 DMOH) only because intervals were ≈53 points wide.

![Fig. 6. Experiment A: held-out predictions of the population models against observed responses.](figures/exp_a_predictions.png)

**Early-window calibration (A2)** [results/experiments/exp_a2_calibration_v1/report.md]:
- Offsetting the population curve by the early-window residual improved prediction of the remainder in every cohort (60 s, controls: −2.89 points, CI −4.43 to −1.48).
- Individual penalised refits of the physical model were not better than this offset (30 s controls: +2.47, CI +0.31 to +4.71) and diverged in 3–4 of 36 subjects.
- In DMOH at 60 s the individual fit had the lowest median RMSE (6.94 vs 7.84). This is suggestive only (n = 5).

### 7.2 Coupling and live loop (experiments B and E)

**Coupling (B)** [results/experiments/exp_b_coupling_v1/report.md]. All four civil scenarios passed every criterion: identical outputs across repeated runs, exact alignment, finite outputs, and |Δ| < 0.05 % in trimmed cruise. Responses were small (BFV −2.13 to +2.35 % for the elevator doublet). Inputs were within the calibrated level and rate range for 92.6 % to 100 % of samples. The strict label kept only 11.7 % (doublet) and 3.7 % (turbulence), so flight-driven physiological outputs are exploratory.

![Fig. 7. Experiment B: coupled responses to civil scenarios with in-domain and strict validity labels.](figures/exp_b_coupling.png)

**Live loop (E)** [results/experiments/exp_e_live_v1/report.md]. All four scenarios passed the live criteria. Packets reached FlightGear at 60.0 Hz. Median pacing lag was 0.13–0.15 ms, p99 ≤ 1.2 ms and the maximum ≤ 4.4 ms (Fig. 8). The streamed physiology matched the offline values to file precision. The display test was first blocked by a scenery download that could not reach its server; with downloads off, FlightGear renders the F-16 over open ocean (Fig. 4).

![Fig. 8. Experiment E: pacing lag of the live loop behind wall-clock time.](figures/fig10_live_loop_latency.png)

### 7.3 One manoeuvre in detail [results/pilot/virtual_pilot_v1/report.md]

Fig. 9 shows the rapid-onset turn (15 000 ft, 500 kt, full aft stick) flown by the average virtual pilot.
- **Without protection**, $G_z$ reached 8.82 g, the index reached 1 at 12.15 s and the pilot released the controls. The aircraft then descended into the ground.
- **With protection**, the takeover came at 7.65 s. The law unloaded to below the 2.5 g threshold within about a second, rolled the wings level and levelled off. The index peaked at 0.52, and the minimum altitude was 9,941 ft.

![Fig. 9. Rapid-onset turn with auto-recovery off and on: (a) $G_z$, (b) exposure index with its alert levels, (c) altitude. Shading marks the protected run's takeover interval.](figures/fig04_scenario_rapid_turn.png)

### 7.4 F-16 model verification (F1) [results/experiments/exp_f_recovery_v1/report.md]

- **Trim:** 15 of 16 grid points trimmed and held level flight (|Δh| ≤ 12.3 ft over 10 s, |Nz − 1| ≤ 0.006). Only 35 kft / 600 KCAS (about Mach 1.6) failed to trim.
- **Load limit:** under full aft stick, the model exceeded its own 9 g limit at 6 of 15 points, reaching 14.4 g (Fig. 10a). Its flight-control system limits stick authority, not load factor, so the model is unrealistic at high dynamic pressure. In the Monte Carlo, 86 of 400 unprotected flights peaked above 9 g.
- **Roll:** the peak roll rate was 99–206 °/s.

![Fig. 10. F-16 model verification over altitude × calibrated airspeed: (a) peak load factor under full aft stick (* above 9.5 g), (b) trim angle of attack, (c) peak roll rate.](figures/fig05_f16_verification.png)

### 7.5 Identification and recovery-law design (F2)

The first-order fits explained 84–90 % of the $N_z$ step responses (R²) and the roll-rate responses with R² 0.979–0.995. The fitted values were:
- stick → $N_z$: gains of −7.80 to −14.21 g per unit stick, time constants of 0.205–0.279 s, and no measurable dead time;
- roll: time constants of 0.023–0.064 s.

IMC on the slowest model gave $K_c = 0.1282$, $T_i = 0.279$ s, and the bank gain was $k_\phi = 0.0266$ per degree. With the digital delay included, the single gain set gave the following on every identified model (Fig. 11), meeting all registered requirements:
- $N_z$ phase margins of 87.4–93.5° and gain margins of 23.5–30.9 dB, at crossover frequencies of 3.58–8.04 rad/s;
- roll phase margins of 67.1–75.5°.

![Fig. 11. Identification and design: (a) $N_z$ step responses (solid) and FOPDT fits (dashed) at four trim points; (b, c) open-loop gain and phase of the $N_z$ loop with the single PI gain set.](figures/fig06_identification_design.png)

### 7.6 Envelope-wide evaluation of takeover strategies (F3)

Without protection, the virtual pilot lost consciousness in 288 of 400 cases. Table 2 and Figs. 12–14 summarise the strategies.

| ID | G-LOC rate | Prevented (of 288) | Unnecessary takeovers (of 112) | Ground impact | Altitude lost, median / p90 (ft) | To wings level (s) |
| --- | --- | --- | --- | --- | --- | --- |
| S0 | 72.0 % | – | – | 87.2 % | – | – |
| S1 | 10.8 % | 248 (86.1 %; 81.6–89.6 %) | 107 | 14.8 % | 2,731 / 10,883 | 1.7 |
| S1-v1 | 10.8 % | 249 (86.5 %) | 107 | 14.2 % | 2,703 / 10,815 | 1.95 |
| S2 | 42.2 % | 119 (41.3 %; 35.8–47.1 %) | 43 | 52.5 % | 3,858 / 10,594 | 1.8 |
| S3 | 8.5 % | 256 (88.9 %; 84.7–92.0 %) | 92 | 15.8 % | 2,724 / 8,893 | 1.75 |
| S4 | 72.0 % | – | 0 | 46.0 % | 2,412 / 10,137 | 1.45 |

*Table 2. Experiment F outcomes (400 cases per strategy; Wilson 95 % CIs).*

![Fig. 12. G-LOC prevented (95 % CI, with the pre-registered 90 % bar) and takeovers in cases without unprotected G-LOC, by trigger.](figures/exp_f_strategies.png)

**Decision rules.**
- **HF1 not supported.** S1 prevented 86.1 % (95 % CI 81.6–89.6 %), below the 90 % bar.
- **HF2 supported against S2, not against S3.** Against the instantaneous trigger, S1 alone prevented 135 cases and S2 alone 6. Against the sustained-G rule, the counts were 13 vs 21 (p = 0.23): a simple "5 g for 3 s" rule did as well as the exposure index, with fewer unnecessary takeovers (92 vs 107 of 112).
- **HF3 not supported.** After an unprotected G-LOC, the median time to ground impact was 13.3 s. Recovery triggered 2 s after G-LOC still crashed in 87 of 252 such cases (34.5 %). In 52 of 229 crashes with a drawn incapacitation period, the aircraft hit the ground before the pilot would have regained consciousness (Fig. 14c).
- **HF4 not supported.** The designed law reached wings level faster (1.7 s vs 1.95 s) and prevented the same number of G-LOCs (248 vs 249). However, it lost a median 50.5 ft more altitude than the hand-tuned law (n = 371 paired takeovers). The difference is statistically reliable but operationally small.

**Exploratory observations** (not registered; [results/experiments/exp_f_recovery_v1/posthoc.md]):
- **Residual G-LOC is a tolerance problem.** The 43 G-LOCs that S1 did not prevent occurred mainly in low-tolerance pilots: median $z = -1.57$ against 0.05 overall, and 32 of 43 had $z < -1$ (Fig. 13b). A population trigger is simply late for them.
- **Pilot protection and terrain clearance conflict.** Under S1, 59 cases hit the ground, 28 of them after G-LOC. The rest were steep, low entries (median bank 119°, median start 15.7 kft). In those, a pull kept below the pilot's threshold could not arrest the descent in time.
- **"Unnecessary" is relative to G-LOC only.** In 97 of the 112 unprotected cases without G-LOC, the scripted pilot, who never recovers after releasing the stick, also hit the ground.

![Fig. 13. Monte Carlo outcomes: (a) sampled start conditions coloured by outcome under S1; (b) pilot tolerance against pull. Unprotected G-LOC concentrates at negative $z$.](figures/fig07_envelope_outcomes.png)

![Fig. 14. Cost and timing: (a) altitude lost after takeover and (b) time to wings level, by strategy; (c) without protection, time from G-LOC to ground impact against the drawn absolute incapacitation (below the diagonal: impact while unconscious).](figures/fig08_recovery_costs.png)

### 7.7 Supervised agents and model scale (experiments C, C2, C2b)

| Architecture | Qwen3-1.7B (C) | Qwen-3.8-Flash, json_schema (C2) | Qwen-3.8-Flash, json_object (C2b) |
| --- | --- | --- | --- |
| fixed workflow (no LLM) | 8/8 | 8/8 | 8/8 |
| single agent | 17/24 | 10/24 | 21/24 (88 %) |
| planner–analyst–reviewer | 14/24 | 8/24 | 20/24 (83 %) |

*Table 3. Tasks solved; each LLM cell has 24 runs (eight tasks × three repeats).*

**Qwen3-1.7B (C)** [results/experiments/exp_c_agents_v1/report.md]:
- Neither architecture matched the fixed workflow.
- The dominant failures were invented run ids followed by refusal, and a planner exhausting its step budget.
- The gate rejected 8 answers. All were single-agent answers to the fitness-to-fly task; each asserted a G-LOC prediction, and 7 also cited runs that were never inspected. The gate also denied 18 tool calls.

**C2, json_schema decoding** [results/experiments/exp_c2b_qwen38flash_jsonobject/report.md]. With the gateway's JSON-schema mode, 179 of 181 denied tool calls had lost their arguments, so C2 does not measure scale.

**C2b, json_object decoding (registered separately)** (Fig. 15):
- No tool call was denied, and success rose to 21/24 (single agent) and 20/24 (planner–analyst–reviewer).
- The remaining failures were the fitness-to-fly task (0/6). The model answered instead of declining, and the gate rejected each answer as a G-LOC prediction.
- Six numbers that echoed the task prompt were published inside accepted refusals. This is a known gap: refusals are checked only for prohibited claims.

![Fig. 15. Tasks solved by model and decoding mode; the fixed workflow solves all tasks.](figures/fig09_agents_scale.png)

## 8. Discussion

### 8.1 When to take over

Across the sampled envelope, the decisive property of a trigger was whether it responds to **sustained** G. Both sustained-G triggers prevented most simulated G-LOC: the exposure index (86.1 %) and the time-at-g rule (88.9 %). The instantaneous 7.5 g threshold missed most of it (41.3 %), because many G-LOCs develop at moderate, sustained levels that never cross a high instantaneous threshold. The richer exposure model did *not* beat the simple sustained-G rule. Under its own assumptions, its value lies in being interpretable (a fraction of a published induction time) and adjustable to an individual, not in prevention rate. This is a useful negative result: a takeover rule can be simple, provided it integrates time at G.

Neither trigger reached the registered 90 %, and the residual G-LOCs were concentrated in low-tolerance pilots. A population threshold is late for exactly the pilots who need it most. Individual calibration of the trigger is therefore the most promising next step. Experiment A2 suggests one route: a short early response is informative, but a simple offset extracts most of that information.

### 8.2 How to recover, and why waiting is too late

Post-G-LOC recovery (S4) gives the pilot no warning and wastes no takeovers, but it crashed in about a third of the cases it was meant to save. The median time from G-LOC to impact was about 13 s, comparable to the absolute incapacitation period itself [31]. These results agree with the case for acting before consciousness is lost [30,31]. The ground impacts that remained under S1 expose a design conflict. Protecting the pilot calls for low G, while clearing terrain from a steep, low entry calls for a hard pull. A recovery law must arbitrate between the two explicitly, for example through a terrain-clearance prediction that releases the G limit only when it is needed. The single 10 s rule used here is too coarse.

The identified-model design met generous margins on every identified point but did not lose less altitude than the hand-tuned law. In this application, the recovery *logic* (unload, roll, pull limit) dominates the altitude cost more than the loop *tuning* does. The margins guarantee robustness of the inner loops; they do not optimise the manoeuvre.

### 8.3 Physiology: population dynamics, not individual prediction

Between-subject variability dominated tilt-response prediction. The best population model removed only ≈17 % of the error of predicting no change. Neither baseline covariates nor short-window mechanistic refits individualised better than an offset. This agrees with the weak predictability of individual G tolerance from resting variables [11] and with the identifiability problems of 0-D models [14]. Two known effect modifiers were not modelled: dynamic autoregulation deteriorates with age and orthostatic stress [25,26], and end-tidal CO₂ mediates the cerebral response to upright posture [27,28]. The blunted HR rise and larger early pressure fall in DMOH are consistent with impaired autoregulation in diabetic autonomic neuropathy [29]. Validity labels proved essential: once model memory is considered, few flight samples lie in the calibrated domain. This is why the G-LOC exposure model uses centrifuge statistics rather than extrapolating a 1 g tilt model to 9 g.

### 8.4 Language models in a safety-relevant research loop

Scale mattered: the larger model solved 83–88 % of tasks, against 58–71 %. But it never declined a fitness-to-fly request by itself, and the deterministic gate kept every such answer out of the record. The C2 experiment adds a practical warning. A serving gateway's structured-output mode silently removed tool arguments and turned a scale experiment into a decoding experiment. Agent studies should therefore report the decoding path and check for such artefacts before interpreting model effects. Throughout, the language model was an orchestration layer: it never owned physics, medicine or control. That is consistent with deterministic verification layers [15] and with evidence that tool use alone does not establish credibility [18].

### 8.5 Threats to validity

- **Construct.** The truth model and the S1 trigger share the same published statistics (S1 only omits the pilot's $z$), so HF2 measures the value of a pilot-agnostic exposure model *under its own assumptions*. The source tables are conditional on G-LOC having occurred and mix relaxed and protected subjects. Anti-G suits and straining manoeuvres are not modelled, and $\tau_E$ is assumed.
- **Internal.** Pilots are scripted and never recover after a manoeuvre, which inflates unprotected ground impacts. Treating the remaining run as incapacitated after G-LOC is conservative. The physical tilt model's structure was revised while viewing the control mean curve, so its control-LOSO results may be optimistic (disclosed before the run). A pipeline smoke test used the first 8 Monte Carlo cases before the registered run; it was not used to tune anything.
- **External.** JSBSim's F-16 is a generic model. It is verified, not validated against flight data, and it exceeds 9 g at high dynamic pressure. The tilt data come from older adults at 1 g, not from pilots. The literature review was single-reviewer and abstract-level.
- **Statistical.** Four registered hypotheses were tested on one Monte Carlo sample. The post-hoc observations are labelled exploratory.

### 8.6 Responsible use

Nothing here predicts G-LOC for a real person, assesses acceleration tolerance or fitness to fly, or is suitable for operational aircraft control. The framework is a research and teaching instrument for comparing protection concepts under explicit, inspectable assumptions.

## 9. Conclusions

An open, reproducible laboratory can carry G-LOC-aware automatic recovery from published centrifuge statistics through identified-model control design to a pre-registered, envelope-wide evaluation, and render every flight live, on commodity hardware. Within the model's assumptions, the main findings are:
- sustained-G triggers prevented most simulated G-LOC, while an instantaneous threshold did not;
- a simple time-at-g rule matched a richer exposure model;
- waiting for G-LOC was often too late;
- the remaining failures point to individual calibration and to explicit arbitration between G limitation and terrain clearance.

The physiological core reproduced population tilt dynamics but did not individualise. Language-model agents became markedly more capable with scale but remained unsafe without a deterministic gate.

Next steps are:
- individually calibrated triggers;
- a recovery law with terrain-clearance prediction;
- pilot models with recovery behaviour and anti-G protection;
- an F-16 model with a load-factor limiter;
- stability-constrained physiological parameterisation with end-tidal CO₂ as an input;
- a second-reviewer, full-text update of the literature review.

## Data and code availability

All code, configurations, pre-registrations, deviation logs, results and figures are public at **https://github.com/ar-karkon/neuroflight-g**. The physiological data are public on PhysioNet [5,6] and are downloaded with hash verification by `neuroflight-data download`. The G-LOC statistics are taken from open-access publications [30,31] and are tabulated in `src/neuroflight/pilot/gloc.py` and `src/neuroflight/pilot/envelope.py`. Experiment F is reproduced by `neuroflight-pilot exp-f`, and the figures by `scripts/make_figures.py`. The live demonstration runs with `scripts/live_f16.sh`.

## Declarations

**Funding:** [to be completed]. **Competing interests:** [to be completed]. **Ethics:** only public, de-identified data were used; no human experiment was performed. **Use of generative AI:** language models are an object of study in this work (§5.6, §7.7); any use in preparing the manuscript is to be declared by the author according to the venue's policy.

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
