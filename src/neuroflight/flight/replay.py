"""Load and replay recorded telemetry without running JSBSim or FlightGear."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pandas as pd

from neuroflight.core.schema import COLUMN_NAMES, TELEMETRY_SCHEMA_VERSION, RunMetadata


class TelemetryIntegrityError(ValueError):
    """Raised when a run's files do not match its recorded metadata."""


def load_run(run_dir: str | Path) -> tuple[RunMetadata, pd.DataFrame]:
    """Load a run, verifying schema version, columns and content hash."""
    run_dir = Path(run_dir)
    meta = RunMetadata.model_validate_json((run_dir / "metadata.json").read_text("utf-8"))

    major = meta.schema_version.split(".")[0]
    if major != TELEMETRY_SCHEMA_VERSION.split(".")[0]:
        raise TelemetryIntegrityError(
            f"schema {meta.schema_version} incompatible with {TELEMETRY_SCHEMA_VERSION}"
        )

    raw = (run_dir / meta.telemetry_file).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != meta.telemetry_sha256:
        raise TelemetryIntegrityError("telemetry hash mismatch: file was modified")

    df = pd.read_csv(run_dir / meta.telemetry_file)
    if tuple(df.columns) != COLUMN_NAMES:
        raise TelemetryIntegrityError(f"unexpected columns: {list(df.columns)}")
    if len(df) != meta.n_samples:
        raise TelemetryIntegrityError("sample count does not match metadata")
    return meta, df


def resample(df: pd.DataFrame, rate_hz: float) -> pd.DataFrame:
    """Linearly interpolate all channels onto a uniform grid at ``rate_hz``.

    Intended for feeding the biomedical model at its own step size. Angles
    are interpolated on unwrapped values to avoid jumps at ±pi.
    """
    t = df["t_s"].to_numpy()
    grid = np.arange(t[0], t[-1] + 1e-9, 1.0 / rate_hz)
    out = {"t_s": grid}
    for col in df.columns:
        if col == "t_s":
            continue
        y = df[col].to_numpy(dtype=float)
        if col in ("phi_rad", "psi_rad"):
            out[col] = np.angle(np.exp(1j * np.interp(grid, t, np.unwrap(y))))
        else:
            out[col] = np.interp(grid, t, y)
    return pd.DataFrame(out, columns=df.columns)


def replay(df: pd.DataFrame) -> Iterator[dict[str, float]]:
    """Yield samples in time order, as a stream consumer would see them."""
    for row in df.itertuples(index=False):
        yield row._asdict()
