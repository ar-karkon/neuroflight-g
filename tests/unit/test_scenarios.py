import pytest
from pydantic import ValidationError

from neuroflight.flight.scenarios import (
    MAX_SURFACE_DELTA,
    ControlEvent,
    Scenario,
    get_approved_scenario,
    load_catalog,
)

BASE = {
    "id": "t",
    "description": "test",
    "aircraft": "c172p",
    "duration_s": 10.0,
    "initial": {
        "altitude_ft": 5000.0,
        "airspeed_kts": 100.0,
        "heading_deg": 0.0,
        "latitude_deg": 0.0,
        "longitude_deg": 0.0,
        "throttle": 0.8,
    },
}


def make(**overrides):
    return Scenario.model_validate({**BASE, **overrides})


def test_catalog_loads_and_is_valid():
    catalog = load_catalog()
    assert {"level_cruise", "elevator_doublet", "aileron_doublet",
            "light_turbulence_cruise"} <= set(catalog)


def test_unknown_scenario_rejected():
    with pytest.raises(KeyError, match="not in the approved catalog"):
        get_approved_scenario("aerobatic_loop")


@pytest.mark.parametrize("value", [MAX_SURFACE_DELTA + 0.01, -0.5, 1.0])
def test_large_surface_input_rejected(value):
    with pytest.raises(ValidationError, match="exceeds limit"):
        ControlEvent(channel="elevator", t_start_s=1, t_end_s=2, value=value)


def test_throttle_out_of_range_rejected():
    with pytest.raises(ValidationError):
        ControlEvent(channel="throttle", t_start_s=1, t_end_s=2, value=0.0)


def test_unapproved_aircraft_rejected():
    with pytest.raises(ValidationError, match="not approved"):
        make(aircraft="f16")


@pytest.mark.parametrize(
    "field,value",
    [("altitude_ft", 500.0), ("airspeed_kts", 160.0), ("throttle", 1.5)],
)
def test_initial_conditions_limits(field, value):
    initial = {**BASE["initial"], field: value}
    with pytest.raises(ValidationError):
        make(initial=initial)


def test_duration_limit():
    with pytest.raises(ValidationError):
        make(duration_s=10_000)


def test_event_after_end_rejected():
    ev = {"channel": "aileron", "t_start_s": 8, "t_end_s": 12, "value": 0.05}
    with pytest.raises(ValidationError, match="ends after"):
        make(events=[ev])


def test_overlapping_events_rejected():
    evs = [
        {"channel": "aileron", "t_start_s": 1, "t_end_s": 3, "value": 0.05},
        {"channel": "aileron", "t_start_s": 2, "t_end_s": 4, "value": -0.05},
    ]
    with pytest.raises(ValidationError, match="overlapping"):
        make(events=evs)


def test_extra_fields_rejected():
    with pytest.raises(ValidationError):
        make(autopilot_override=True)
