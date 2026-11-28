"""Approved, pre-defined civil flight scenarios.

Scenarios are data, validated against hard limits. Nothing outside the
approved catalog can be run through the public API; this is the foundation
the deterministic supervisor (Phase 5) builds on. Limits are deliberately
conservative: gentle inputs, a light civil aircraft, normal flight envelope.
"""

from __future__ import annotations

import tomllib
from importlib import resources
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

# Hard limits applied to every scenario, regardless of where it came from.
MAX_DURATION_S = 300.0
MAX_SURFACE_DELTA = 0.15  # normalised aileron/elevator/rudder offset from trim
THROTTLE_RANGE = (0.3, 1.0)
APPROVED_AIRCRAFT = frozenset({"c172p"})
AIRSPEED_RANGE_KTS = (80.0, 120.0)
MIN_ALTITUDE_FT = 3000.0
MAX_ALTITUDE_FT = 10000.0

Channel = Literal["aileron", "elevator", "rudder", "throttle"]


class InitialConditions(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    altitude_ft: float = Field(ge=MIN_ALTITUDE_FT, le=MAX_ALTITUDE_FT)
    airspeed_kts: float = Field(ge=AIRSPEED_RANGE_KTS[0], le=AIRSPEED_RANGE_KTS[1])
    heading_deg: float = Field(ge=0.0, lt=360.0)
    latitude_deg: float = Field(ge=-80.0, le=80.0)
    longitude_deg: float = Field(ge=-180.0, le=180.0)
    throttle: float = Field(ge=THROTTLE_RANGE[0], le=THROTTLE_RANGE[1])


class ControlEvent(BaseModel):
    """A rectangular input pulse added to the trimmed control value.

    For surfaces, ``value`` is an offset from trim; for throttle it is an
    absolute command held for the pulse.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    channel: Channel
    t_start_s: float = Field(ge=0.0)
    t_end_s: float = Field(gt=0.0)
    value: float

    @model_validator(mode="after")
    def _check(self) -> "ControlEvent":
        if self.t_end_s <= self.t_start_s:
            raise ValueError("t_end_s must be after t_start_s")
        if self.channel == "throttle":
            lo, hi = THROTTLE_RANGE
            if not lo <= self.value <= hi:
                raise ValueError(f"throttle must be within {THROTTLE_RANGE}")
        elif abs(self.value) > MAX_SURFACE_DELTA:
            raise ValueError(
                f"{self.channel} offset {self.value} exceeds limit ±{MAX_SURFACE_DELTA}"
            )
        return self


class Turbulence(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    severity: Literal["none", "light"] = "none"
    windspeed_20ft_kts: float = Field(default=0.0, ge=0.0, le=15.0)


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^[a-z0-9_]+$")
    description: str
    aircraft: str
    duration_s: float = Field(gt=0.0, le=MAX_DURATION_S)
    initial: InitialConditions
    events: tuple[ControlEvent, ...] = ()
    turbulence: Turbulence = Turbulence()

    @model_validator(mode="after")
    def _check(self) -> "Scenario":
        if self.aircraft not in APPROVED_AIRCRAFT:
            raise ValueError(f"aircraft {self.aircraft!r} is not approved")
        for ev in self.events:
            if ev.t_end_s > self.duration_s:
                raise ValueError(f"event on {ev.channel} ends after scenario end")
        # Overlapping pulses on one channel would make the command ambiguous.
        by_channel: dict[str, list[ControlEvent]] = {}
        for ev in self.events:
            by_channel.setdefault(ev.channel, []).append(ev)
        for ch, evs in by_channel.items():
            evs = sorted(evs, key=lambda e: e.t_start_s)
            for a, b in zip(evs, evs[1:]):
                if b.t_start_s < a.t_end_s:
                    raise ValueError(f"overlapping events on channel {ch}")
        return self


def load_catalog(path: str | None = None) -> dict[str, Scenario]:
    """Load and validate the approved scenario catalog.

    By default the catalog shipped inside the package is used. A different
    path is accepted for testing, but every entry is still validated against
    the same hard limits.
    """
    if path is None:
        text = resources.files(__package__).joinpath("approved_scenarios.toml").read_text()
    else:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    raw = tomllib.loads(text)
    catalog: dict[str, Scenario] = {}
    for entry in raw.get("scenario", []):
        sc = Scenario.model_validate(entry)
        if sc.id in catalog:
            raise ValueError(f"duplicate scenario id {sc.id!r}")
        catalog[sc.id] = sc
    return catalog


def get_approved_scenario(scenario_id: str) -> Scenario:
    catalog = load_catalog()
    try:
        return catalog[scenario_id]
    except KeyError:
        raise KeyError(
            f"scenario {scenario_id!r} is not in the approved catalog; "
            f"available: {sorted(catalog)}"
        ) from None
