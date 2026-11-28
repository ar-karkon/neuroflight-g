# Limitations (current state)

- Only the flight-simulation baseline exists. There is no physiological
  model, ML model or LLM agent yet; no biomedical results of any kind.
- Telemetry is simulated output of a generic light-aircraft model. It is not
  a measurement of any aircraft or person.
- Control inputs are open-loop pulses around trim; there is no autopilot or
  closed-loop controller, so long runs after a disturbance may drift.
- `gz_pilot_g` is the specific force at JSBSim's modelled eye point; seat
  geometry, posture and body position of a real occupant are not modelled.
- Orthostatic (tilt) datasets planned for the biomedical model do not
  establish validity under flight accelerations; any coupling will be
  labelled exploratory outside the data domain.
- Not for operational aircraft control, clinical use, fitness-to-fly
  decisions or acceleration-tolerance assessment.
