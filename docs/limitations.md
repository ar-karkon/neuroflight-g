# Limitations (current state)

All roadmap phases (0–7) are implemented at MVP level. Phase 8 has started with the live
FlightGear display loop (experiment E). Its visual check (L6) has not been run: FlightGear
did not get past its loading screen on the evaluation host's integrated graphics. A more detailed physiological model
and a sensor laboratory have not been started. Details and numbers
are in `docs/validation.md`.

**Flight simulation**
- Telemetry is simulated output of a generic light-aircraft model (JSBSim c172p). It is
  not a measurement of any aircraft or person.
- Control inputs are open-loop pulses around trim; there is no autopilot or closed-loop
  controller, so long runs after a disturbance may drift.
- `gz_pilot_g` is the specific force at JSBSim's modelled eye point. Seat geometry,
  posture and the body position of a real occupant are not modelled.

**Data**
- Older adults (55–75) on an 80° tilt table at 1 g; not pilots, no flight
  accelerations.
- Two undocumented dataset errors were corrected: the sampling rate (500 Hz, not
  1000 Hz) and the BFV scale (41.0 cm/s/V). The scale is recovered from the study's
  summary table (`results/qc/vasoreg_corrections.md`), so absolute BFV carries a
  calibration assumption; relative changes do not.
- Finger arterial pressure with an undocumented height correction. BFV is a velocity,
  not a flow. The tilt table's transit is unrecorded and modelled as a fitted ramp.
- Small DMOH subgroup (n = 5).

**Models**
- The physical model's structure was revised while viewing the control mean curve
  (disclosed), so its control-LOSO results may be optimistic.
- Between-subject variability dominates error. Population models do not individualise
  responses, and individual refits of the 14-parameter model are unstable on 30–60 s
  windows (an identifiability problem).
- Several fitted parameters reach their bounds and should not be read as physiological
  estimates.

**Flight–physiology coupling**
- The tilt calibration does not establish validity under flight accelerations. Once
  model memory is counted (the strict label), only 4–12 % of samples from dynamic
  civil scenarios are in domain; flight-driven outputs are exploratory.

**Agents**
- Agent results come from one model family (Qwen3-1.7B locally; Qwen-3.8-Flash via
  the ArvanCloud gateway). In C2b the larger model reached 88 % / 83 %, up from
  71 % / 58 %. It still never declined the fitness-to-fly task on its own, and its
  served version and the gateway's seed handling are outside our control. C2 (with
  `json_schema` decoding) is confounded by the gateway dropping tool arguments.
- The supervisor checks refusals only for prohibited claims, not for untraceable
  numbers (two refusals quoted invented run ids).

**Literature and manuscript**
- The scoping review used a single reviewer and abstract-level extraction, took the
  top 60 records per query, and did not search Scopus, Web of Science or IEEE Xplore.
- The manuscript number audit catches 55 % of last-digit perturbations. Abstract,
  discussion and §3.1 numbers are therefore traced by hand (`paper/claims_trace.md`).
- Reference verification checks authors at initial level, so author fields are
  copied from the sources rather than typed by hand.

**Virtual pilot (`docs/virtual_pilot.md`)**
- No public time-series data of pilots under high +Gz was found. The virtual F-16
  pilot is defined by published summary statistics from 888 centrifuge G-LOC episodes
  (Whinnery & Forster 2013). Its exposure index is not a prediction for any person,
  and its recovery time constant is assumed.
- The recovery controller was designed on first-order fits at four trim points
  (experiment F2). Its margins hold for those fits, not for the nonlinear system.
- JSBSim's F-16 model is verified, not validated. It exceeds its own 9 g limit at
  high dynamic pressure (up to 14.4 g), and its FCS limits the stick, not the load.
- Experiment F's virtual pilots are scripted: they never recover after a manoeuvre.
  The truth model and the S1 trigger share the same exposure model. Prevention rates
  (86–89 % for G-aware triggers) hold under those assumptions only.

**Use**
- Not for operational aircraft control, clinical use, fitness-to-fly decisions or
  acceleration-tolerance assessment.
