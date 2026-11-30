# Virtual F-16 pilot: G-LOC exposure monitor and automatic recovery

`neuroflight-pilot` flies JSBSim's bundled `f16` model with a scripted virtual pilot. It
tracks a G-LOC exposure index for that pilot and, when the index reaches the takeover
level, hands the controls to a deterministic recovery controller. A live dashboard
shows the flight on a head-up display (attitude, flight-path marker, heading, speed,
altitude, g, mode annunciations), plus the pilot and the alerts. It is a browser
display; FlightGear is not needed.

```bash
neuroflight-pilot run --out results/pilot/virtual_pilot_v1   # all scenarios, protection off and on
neuroflight-pilot serve                                       # dashboard at http://127.0.0.1:8765/
```

## Pilot data: what exists publicly

Searched on 2026-11-30 (Europe PMC, PubMed, web): no public time-series dataset of
fighter-pilot physiology under high +Gz was found.

| Source | What it has | Usable here? |
| --- | --- | --- |
| Whinnery & Forster 2013, *Extreme Physiol Med* 2:19 (open access) | Summary tables of 888 G-LOC episodes on USAF/USN centrifuges, mostly experienced fighter pilots: induction time by +Gz level and by onset rate | **Yes**: defines the virtual pilot |
| Roumengous et al. 2024, *Front Neuroergon* (fNIRS at 5–9 Gz, 6 aircrew) | Cerebral oxygenation, HR | No: data "available from the authors" only |
| ADAPT (MIDL 2024), fighter-pilot G-LOC dataset | Multimodal centrifuge signals | No public release found |
| HAPP, *Sci Data* 2026 (figshare 10.6084/m9.figshare.29947679) | SpO₂, HR, respiration of 20 volunteers in a hypobaric chamber | Hypoxia, not +Gz; CC BY-NC-ND; figshare refused automated access |

So the virtual pilot is built from **published population statistics of real pilots**.
It is not a recording of any person.

## Exposure index

While +Gz ≥ the pilot's threshold (2.5 g, the lowest level with a G-LOC in the rapid-onset
data), the index rises by `dt / T(G, onset)`, where `T` is the loss-of-consciousness
induction time from the source's tables:

- rapid onset (≥ 1 G/s): Table 1 by +Gz level (for example, 9.64 s at 7–8 G and 9.00 s at 8–9 G);
- transitional onset (0.2–1 G/s): Table 1 scaled by Table 2;
- gradual onset (≤ 0.2 G/s): Table 3;
- never under the 5 s minimum observed.

A pilot tolerance `z` shifts every time by z·SD. Below the threshold, the index decays
with τ = 10 s. This value is **an assumption**: the source does not describe recovery.

| Level | Index | Meaning |
| --- | --- | --- |
| caution | ≥ 0.25 | sustained +Gz above threshold |
| warning / takeover | ≥ 0.5 | at ≥ 7 G this is 4.8 s, before the fastest G-LOC ever observed (5 s) |
| simulated G-LOC | ≥ 1.0 | the virtual pilot reaches the mean induction time; pilot inputs stop |

## Recovery controller

The recovery controller is deterministic feedback that runs at the flight-model rate
(120 Hz). It is not a language model: a language model needs seconds per answer, and
G-LOC develops in seconds. The controller's steps:

1. unload: the stick goes to neutral, and the roll input stays small until load
   factor < limit;
2. roll the wings level;
3. level off with a closed-loop pull limited to 2.3 g (just under the pilot's
   threshold, so the index decays).

When the projected ground impact is under 10 s away, the pull limit is raised to 5 g.
In a dive (flight-path angle < −10°), the controller sets idle throttle and the speed
brake.

## Results (`results/pilot/virtual_pilot_v1/report.md`)

| Scenario | Auto-recovery | Max +Gz | Max index | Takeover | Simulated G-LOC | Min altitude | Ground impact |
| --- | --- | --- | --- | --- | --- | --- | --- |
| rapid 9 g turn | off | 8.16 | 1.04 | — | 13.0 s | — | yes |
| rapid 9 g turn | on | 7.26 | 0.58 | 8.25 s | — | 7,448 ft | no |
| gradual spiral | off | 9.65 | 1.02 | — | 28.3 s | 9,830 ft | no |
| gradual spiral | on | 7.68 | 0.58 | 20.3 s | — | 2,324 ft | no |
| moderate turn | off | 5.03 | 1.02 | — | 15.7 s | — | yes |
| moderate turn | on | 4.33 | 0.56 | 9.5 s | — | 5,452 ft | no |

With protection on, no scenario reached the simulated G-LOC or the ground. Without it,
all three reached the simulated G-LOC, and two of them flew into the ground afterwards.

## Limitations

- The source tables are conditional on G-LOC having occurred. They mix relaxed and
  protected (anti-G suit, straining) subjects and give no individual curve. The index
  is an exposure measure, **not a prediction** for any person.
- The 2.5 g threshold is conservative, so moderate sustained turns raise alerts.
  Anti-G protection is not modelled.
- The tilt-calibrated physiology model is valid only up to about 1 g. Its HR and MAP
  outputs are therefore hidden during manoeuvres. The eye-level pressure is a
  hydrostatic illustration with assumed values: MAP 100 mmHg, heart–eye distance
  0.30 m, seat back 30°.
- The pilot's inputs are scripted. The controller is tuned for these three scenarios
  in a generic JSBSim F-16 model. It is not a flight-control law and was not checked
  across the flight envelope.
- This is not for operational aircraft control, clinical use, fitness-to-fly decisions
  or acceleration-tolerance assessment.
