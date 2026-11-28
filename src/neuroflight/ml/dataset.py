"""Tilt-response dataset for experiment A.

Each subject becomes a ``SubjectCurves`` with:
* ``t``  — seconds from tilt onset over the evaluation horizon (1 Hz)
* ``gz`` — hydrostatic input at those times
* ``y``  — array (n_targets, T) of % change from the subject's baseline,
           NaN where no valid beat was close enough
* ``baseline`` — absolute baseline values (mean over [-60, 0) s)
"""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class TaskConfig:
    targets: tuple[str, ...]
    baseline_s: tuple[float, float]
    horizon_s: tuple[float, float]
    early_s: tuple[float, float]
    covariates: tuple[str, ...]
    qc_report: str
    processed_dir: str
    raw: dict = field(default_factory=dict, compare=False, repr=False)

    @classmethod
    def from_toml(cls, path: str | Path) -> "TaskConfig":
        cfg = tomllib.loads(Path(path).read_text())
        t = cfg["task"]
        return cls(
            targets=tuple(t["targets"]),
            baseline_s=tuple(t["baseline_s"]),
            horizon_s=tuple(t["horizon_s"]),
            early_s=tuple(t["early_s"]),
            covariates=tuple(cfg["hybrid"]["covariates"]),
            qc_report=cfg["experiment"]["qc_report"],
            processed_dir=cfg["experiment"]["processed_dir"],
            raw=cfg,
        )


@dataclass
class SubjectCurves:
    subject: str
    group: str
    t: np.ndarray
    gz: np.ndarray
    y: np.ndarray
    baseline: dict[str, float]

    def covariate_vector(self, names: tuple[str, ...]) -> np.ndarray:
        return np.array([self.baseline[n] for n in names], dtype=float)


def load_subject(path: Path, subject: str, group: str, cfg: TaskConfig) -> SubjectCurves:
    g = pd.read_csv(path)
    base = g[(g.t_s >= cfg.baseline_s[0]) & (g.t_s < cfg.baseline_s[1])]
    names = set(cfg.targets) | set(cfg.covariates)
    baseline = {n: float(base[n].mean()) for n in names}
    lo, hi = cfg.horizon_s
    h = g[(g.t_s >= lo) & (g.t_s < hi)]
    if not h.tilted.all():
        raise ValueError(f"{subject}: tilt ends inside the evaluation horizon")
    y = np.vstack([100.0 * (h[v].to_numpy() - baseline[v]) / baseline[v] for v in cfg.targets])
    return SubjectCurves(subject, group, h.t_s.to_numpy(float), h.gz_body_g.to_numpy(float),
                         y, baseline)


def load_dataset(cfg: TaskConfig) -> list[SubjectCurves]:
    qc = json.loads(Path(cfg.qc_report).read_text())
    proc = Path(cfg.processed_dir)
    out = []
    for s in qc["subjects"]:
        if not s["usable_for_primary"]:
            continue
        path = proc / f"{s['subject']}_grid1hz.csv"
        if not path.exists():
            raise FileNotFoundError(f"{path} missing; run `neuroflight-data features vasoreg`")
        out.append(load_subject(path, s["subject"], s["group"], cfg))
    return out
