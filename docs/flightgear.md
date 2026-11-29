# Live runs with FlightGear (Phase 8)

FlightGear is a **display only**. JSBSim, inside `neuroflight`, computes all physics.
Its standard FGNetFDM stream (UDP, protocol v24) moves the aircraft in FlightGear, and
nothing is read back. Control inputs come only from the approved scenario, so a live
run records the same telemetry as a headless one (experiment E, L1).

## Install FlightGear (once)

```bash
sudo apt install flightgear
```

The package installs FlightGear 2024.1 and its base scenery and aircraft data.

## Run

Terminal 1 (FlightGear, external flight model, listening on UDP 5500):

```bash
fgfs --fdm=null --native-fdm=socket,in,60,,5500,udp --aircraft=c172p --disable-ai-traffic --disable-real-weather-fetch --disable-terrasync --disable-splash-screen --disable-clouds --fog-fastest --geometry=1024x768
```

Terminal 2 (NeuroFlight G, real time, with physiology computed online):

```bash
neuroflight-fly elevator_doublet --live --fg-port 5500
```

Or run both with `scripts/live_flightgear.sh elevator_doublet`.

Once per second the terminal prints simulated time, gz, the HR / MAP / BFV % change and
the causal validity label. A live run writes the usual `telemetry.csv` and
`metadata.json`, plus `live/physiology_stream.csv`, `live/timing.csv` and
`live/live.json`.

Without FlightGear, `--no-fg` runs the same real-time loop without the display stream.

The extra options switch off scenery downloads, clouds and the splash screen, so FlightGear
can load on modest hardware. On the evaluation host (4 cores, integrated graphics)
FlightGear 2024.1 still did not get past its loading screen.

## Visual check (experiment E, L6)

1. Start FlightGear as above and wait until the aircraft is on screen.
2. Run `neuroflight-fly elevator_doublet --live`.
3. Pass if the c172p pitches up and down twice around t = 10–14 s and then returns to
   level flight. Save a screenshot under `results/experiments/exp_e_live_v1/` and record
   the result in `docs/validation.md`.

## What the live loop does not do

* It does not accept joystick or FlightGear inputs. Pilot-in-the-loop control would
  make runs irreproducible and would need its own approval and safety review.
* It does not show physiology inside FlightGear.
* It does not make any physiological output less exploratory: the validity labels are
  the same as offline, computed causally.
