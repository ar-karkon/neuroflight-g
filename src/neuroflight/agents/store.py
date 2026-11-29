"""Research result store: completed flight runs and their coupled physiology.

The store is the only thing agents can read. It holds, per run, the flight
telemetry + metadata and the coupled physiology output written by
``neuroflight.coupling``. Agents never see raw human data.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from neuroflight.coupling import flight_physiology as fp
from neuroflight.flight.replay import load_run
from neuroflight.flight.runner import run_scenario


@dataclass
class ResearchStore:
    root: Path
    model_path: Path = fp.DEFAULT_MODEL

    def __post_init__(self):
        self.root = Path(self.root)
        self.root.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------- writing
    def run_experiment(self, scenario_id: str, seed: int = 1) -> str:
        """Fly an approved scenario and couple it. Returns the new run id."""
        n = len(self.run_ids()) + 1
        run_id = f"r{n:03d}-{scenario_id}-s{seed}"
        res = run_scenario(scenario_id, self.root, seed=seed, run_id=run_id)
        fp.couple_run(res.run_dir, self.model_path)
        return run_id

    # ------------------------------------------------------------- reading
    def run_ids(self) -> list[str]:
        # <root>/<run_id>/physiology/metadata.json
        return sorted(p.parent.parent.name for p in self.root.glob("*/physiology/metadata.json"))

    def exists(self, run_id: str) -> bool:
        return run_id in self.run_ids()

    def simulation_summary(self, run_id: str) -> dict:
        meta, df = load_run(self.root / run_id)
        return {
            "run_id": run_id,
            "scenario_id": meta.scenario_id,
            "duration_s": round(float(df.t_s.iloc[-1]), 2),
            "n_samples": int(len(df)),
            "gz_pilot_g_min": round(float(df.gz_pilot_g.min()), 3),
            "gz_pilot_g_max": round(float(df.gz_pilot_g.max()), 3),
            "max_abs_bank_deg": round(float(np.degrees(df.phi_rad.abs().max())), 2),
            "mean_airspeed_kcas": round(float(df.vcas_m_s.mean() / 0.514444), 1),
            "altitude_change_m": round(float(df.alt_m.iloc[-1] - df.alt_m.iloc[0]), 1),
            "flight_quality_valid": bool(meta.quality["valid"]),
            "engine": f"JSBSim {meta.engine_version}",
            "seed": meta.random_seed,
        }

    def biomedical_summary(self, run_id: str) -> dict:
        d = self.root / run_id / "physiology"
        meta = json.loads((d / "metadata.json").read_text())
        df = pd.read_csv(d / "coupled.csv")
        out = {"run_id": run_id, "model": meta["model"],
               "in_domain_fraction": round(meta["in_domain_fraction"], 3),
               "in_domain_strict_fraction": round(meta["in_domain_strict_fraction"], 3)}
        for c, name in (("hr_pct", "hr"), ("map_pct", "map"), ("bfv_pct", "bfv")):
            out[f"{name}_change_pct_min"] = round(float(df[c].min()), 3)
            out[f"{name}_change_pct_max"] = round(float(df[c].max()), 3)
        return out
