"""Versioned telemetry data contract shared by the flight and biomedical modules.

Every telemetry column has a fixed name, SI (or explicitly dimensionless) unit
and description. Downstream code must refer to these names, never to raw
JSBSim property strings.

Sign conventions
----------------
* Body axes follow JSBSim: x forward, y right, z down.
* ``n*_pilot_g`` are JSBSim specific-force load factors at the modelled pilot
  eye point, in body axes, in units of g. In steady level flight
  ``nz_pilot_g`` is about -1.
* ``gz_pilot_g`` is the aerospace-medicine head-to-foot convention
  (+Gz = eyeballs down), defined as ``-nz_pilot_g``; about +1 in level flight.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TELEMETRY_SCHEMA_VERSION = "1.0.0"


class Column(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    unit: str
    description: str


TELEMETRY_COLUMNS: tuple[Column, ...] = (
    Column(name="t_s", unit="s", description="Simulation time since scenario start"),
    Column(name="lat_deg", unit="deg", description="Geodetic latitude"),
    Column(name="lon_deg", unit="deg", description="Longitude"),
    Column(name="alt_m", unit="m", description="Altitude above mean sea level"),
    Column(name="phi_rad", unit="rad", description="Roll angle"),
    Column(name="theta_rad", unit="rad", description="Pitch angle"),
    Column(name="psi_rad", unit="rad", description="True heading"),
    Column(name="p_rad_s", unit="rad/s", description="Body roll rate"),
    Column(name="q_rad_s", unit="rad/s", description="Body pitch rate"),
    Column(name="r_rad_s", unit="rad/s", description="Body yaw rate"),
    Column(name="vcas_m_s", unit="m/s", description="Calibrated airspeed"),
    Column(name="vtas_m_s", unit="m/s", description="True airspeed"),
    Column(name="alpha_rad", unit="rad", description="Angle of attack"),
    Column(name="beta_rad", unit="rad", description="Sideslip angle"),
    Column(name="nx_pilot_g", unit="g", description="Specific force at pilot, body x"),
    Column(name="ny_pilot_g", unit="g", description="Specific force at pilot, body y"),
    Column(name="nz_pilot_g", unit="g", description="Specific force at pilot, body z (JSBSim sign)"),
    Column(name="gz_pilot_g", unit="g", description="Head-to-foot load factor, +Gz = -nz_pilot_g"),
    Column(name="aileron_cmd", unit="1", description="Aileron command, normalised [-1, 1]"),
    Column(name="elevator_cmd", unit="1", description="Elevator command, normalised [-1, 1]"),
    Column(name="rudder_cmd", unit="1", description="Rudder command, normalised [-1, 1]"),
    Column(name="throttle_cmd", unit="1", description="Throttle command, normalised [0, 1]"),
)

COLUMN_NAMES: tuple[str, ...] = tuple(c.name for c in TELEMETRY_COLUMNS)


class RunMetadata(BaseModel):
    """Provenance stored next to every telemetry file (``metadata.json``)."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str = TELEMETRY_SCHEMA_VERSION
    run_id: str
    created_utc: datetime
    scenario_id: str
    scenario: dict
    aircraft: str
    engine: Literal["jsbsim"] = "jsbsim"
    engine_version: str
    neuroflight_version: str
    git_commit: str | None = None
    integration_dt_s: float = Field(gt=0)
    sample_rate_hz: float = Field(gt=0)
    n_samples: int = Field(ge=0)
    random_seed: int
    columns: list[Column]
    telemetry_file: str = "telemetry.csv"
    telemetry_sha256: str
    quality: dict
    validity_domain: str = (
        "Civil, gentle, pre-approved scenarios only. Simulated data; "
        "not a measurement of any human or aircraft."
    )
