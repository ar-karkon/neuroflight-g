"""Rule-based quality control for the orthostatic dataset.

The rules are fixed *before* any modelling and applied identically to every
subject, so channel exclusions are reproducible and not tuned on results.
All checks use the analysis window around the stand-up marker, because that
is the only part the transient-response experiments use.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np
import pandas as pd

# Analysis window relative to the stand-up marker.
WINDOW_S = (-120.0, 60.0)
SMOOTH_S = 5.0  # moving-average length used for level checks

# Physiological plausibility limits for a seated/standing healthy young adult.
ABP_LEVEL_MMHG = (50.0, 150.0)  # 5-s smoothed radial ABP
ABP_MIN_STD_MMHG = 1.0  # flat line => sensor failure
BFV_LEVEL_CM_S = (20.0, 120.0)  # median MCA BFV
BFV_MAX_DROPOUT_FRAC = 0.05  # samples < 5 cm/s (lost insonation)
BFV_DROPOUT_CM_S = 5.0
MAX_GAP_S = 1.0  # longest allowed gap between samples


@dataclass
class ChannelQC:
    usable: bool
    reasons: list[str] = field(default_factory=list)
    stats: dict = field(default_factory=dict)


@dataclass
class SubjectQC:
    subject: str
    excluded_by_authors: bool
    stand_t_s: float | None
    n_samples_window: int
    median_fs_hz: float | None
    max_gap_s: float | None
    channels: dict[str, ChannelQC]

    @property
    def usable_for_primary(self) -> bool:
        """ABP plus at least one BFV side usable, and not author-excluded."""
        ch = self.channels
        return (
            not self.excluded_by_authors
            and self.stand_t_s is not None
            and ch["abp_mmhg"].usable
            and (ch["bfv_r_cm_s"].usable or ch["bfv_l_cm_s"].usable)
        )

    def to_dict(self) -> dict:
        d = asdict(self)
        d["usable_for_primary"] = self.usable_for_primary
        return d


def _smooth(t: np.ndarray, x: np.ndarray, seconds: float) -> np.ndarray:
    fs = 1.0 / np.median(np.diff(t))
    n = max(1, int(round(seconds * fs)))
    return pd.Series(x).rolling(n, center=True, min_periods=1).mean().to_numpy()


def check_abp(t: np.ndarray, x: np.ndarray) -> ChannelQC:
    reasons = []
    sm = _smooth(t, x, SMOOTH_S)
    lo, hi = float(np.min(sm)), float(np.max(sm))
    std = float(np.std(x))
    if std < ABP_MIN_STD_MMHG:
        reasons.append(f"flat signal (std {std:.2f} mmHg)")
    if lo < ABP_LEVEL_MMHG[0] or hi > ABP_LEVEL_MMHG[1]:
        reasons.append(
            f"5-s level {lo:.0f}-{hi:.0f} mmHg outside {ABP_LEVEL_MMHG[0]:.0f}-{ABP_LEVEL_MMHG[1]:.0f}"
        )
    return ChannelQC(
        usable=not reasons,
        reasons=reasons,
        stats={"smoothed_min": lo, "smoothed_max": hi, "median": float(np.median(x)), "std": std},
    )


def check_bfv(t: np.ndarray, x: np.ndarray) -> ChannelQC:
    reasons = []
    med = float(np.median(x))
    dropout = float(np.mean(x < BFV_DROPOUT_CM_S))
    if not BFV_LEVEL_CM_S[0] <= med <= BFV_LEVEL_CM_S[1]:
        reasons.append(
            f"median {med:.1f} cm/s outside {BFV_LEVEL_CM_S[0]:.0f}-{BFV_LEVEL_CM_S[1]:.0f}"
        )
    if dropout > BFV_MAX_DROPOUT_FRAC:
        reasons.append(f"{dropout:.0%} of samples below {BFV_DROPOUT_CM_S:.0f} cm/s")
    return ChannelQC(
        usable=not reasons,
        reasons=reasons,
        stats={"median": med, "dropout_frac": dropout, "p5": float(np.percentile(x, 5)),
               "p95": float(np.percentile(x, 95))},
    )


def subject_qc(subject: str, df: pd.DataFrame, stand_t: float | None,
               excluded_by_authors: bool = False) -> SubjectQC:
    channels = ("abp_mmhg", "bfv_r_cm_s", "bfv_l_cm_s")
    if stand_t is None:
        missing = ChannelQC(usable=False, reasons=["no stand-up marker in search window"])
        return SubjectQC(subject, excluded_by_authors, None, 0, None, None,
                         {c: missing for c in channels})

    w = df[(df.t_s >= stand_t + WINDOW_S[0]) & (df.t_s <= stand_t + WINDOW_S[1])]
    t = w.t_s.to_numpy()
    gaps = np.diff(t)
    max_gap = float(gaps.max()) if len(gaps) else None
    fs = float(1.0 / np.median(gaps)) if len(gaps) else None

    result = {
        "abp_mmhg": check_abp(t, w.abp_mmhg.to_numpy()),
        "bfv_r_cm_s": check_bfv(t, w.bfv_r_cm_s.to_numpy()),
        "bfv_l_cm_s": check_bfv(t, w.bfv_l_cm_s.to_numpy()),
    }
    if max_gap is None or max_gap > MAX_GAP_S:
        for qc in result.values():
            qc.usable = False
            qc.reasons.append(f"sampling gap {max_gap} s exceeds {MAX_GAP_S} s")
    return SubjectQC(subject, excluded_by_authors, stand_t, len(w), fs, max_gap, result)


def rules() -> dict:
    """The QC configuration, recorded alongside every report."""
    return {
        "window_s": WINDOW_S,
        "smooth_s": SMOOTH_S,
        "abp_level_mmhg": ABP_LEVEL_MMHG,
        "abp_min_std_mmhg": ABP_MIN_STD_MMHG,
        "bfv_level_cm_s": BFV_LEVEL_CM_S,
        "bfv_max_dropout_frac": BFV_MAX_DROPOUT_FRAC,
        "bfv_dropout_cm_s": BFV_DROPOUT_CM_S,
        "max_gap_s": MAX_GAP_S,
    }
