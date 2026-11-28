import math

import numpy as np
import pandas as pd

from neuroflight.core.schema import COLUMN_NAMES
from neuroflight.flight.replay import replay, resample


def synthetic(n=11, rate=10.0):
    t = np.arange(n) / rate
    data = {c: np.zeros(n) for c in COLUMN_NAMES}
    data["t_s"] = t
    data["alt_m"] = 1000.0 + 10.0 * t
    # heading crosses +pi -> -pi
    data["psi_rad"] = np.where(t < 0.5, math.pi - 0.05, -math.pi + 0.05)
    return pd.DataFrame(data, columns=list(COLUMN_NAMES))


def test_resample_linear_and_uniform():
    out = resample(synthetic(), 20.0)
    assert np.allclose(np.diff(out["t_s"]), 0.05)
    assert np.allclose(out["alt_m"], 1000.0 + 10.0 * out["t_s"])
    assert list(out.columns) == list(COLUMN_NAMES)


def test_resample_heading_does_not_sweep_through_zero():
    out = resample(synthetic(), 100.0)
    # interpolating raw values would pass through ~0 rad; unwrapped stays near ±pi
    assert (np.abs(out["psi_rad"]) > math.pi - 0.1).all()


def test_replay_preserves_order():
    df = synthetic()
    ts = [s["t_s"] for s in replay(df)]
    assert ts == list(df["t_s"])
