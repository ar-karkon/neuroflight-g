"""Rule-based QC of day-2 head-up tilt records (Cerebral Vasoregulation in Diabetes).

Rules are fixed before modelling and applied to every record in the window
[-120 s, +300 s] around the first tilt onset. Heart rate is derived from ECG
with the XQRS detector and reported as a sanity check on the tilt timing; it
is never used to select or exclude the tilt itself.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from neuroflight import __version__
from neuroflight.biomedical.datasets import vasoreg as ds

WINDOW_S = (-120.0, 300.0)
SMOOTH_S = 5.0
ABP_LEVEL_MMHG = (40.0, 180.0)  # 5-s smoothed finger ABP, supine and tilted
ABP_MIN_STD_MMHG = 1.0
BFV_LEVEL_CM_S = (15.0, 120.0)  # median MCA BFV, older adults
BFV_DROPOUT_CM_S = 5.0
BFV_MAX_DROPOUT_FRAC = 0.05
HR_PLAUSIBLE_BPM = (35.0, 150.0)

ATTRIBUTION = (
    f"Derived from Novak V et al. Cerebral Vasoregulation in Diabetes (v{ds.VERSION}). "
    f"PhysioNet, 2020. doi:{ds.DOI}. Licensed CC BY 4.0."
)


@dataclass
class ChannelQC:
    usable: bool
    reasons: list[str] = field(default_factory=list)
    stats: dict = field(default_factory=dict)


@dataclass
class TiltQC:
    subject: str
    group: str
    n_marker_pulses: int
    tilt: dict
    hr_pre_bpm: float | None
    hr_post_bpm: float | None
    channels: dict[str, ChannelQC]

    @property
    def usable_for_primary(self) -> bool:
        ch = self.channels
        return (
            self.tilt["source"] is not None
            and ch["abp_mmhg"].usable
            and (ch["bfv_r_cm_s"].usable or ch["bfv_l_cm_s"].usable)
        )

    def to_dict(self) -> dict:
        d = asdict(self)
        d["usable_for_primary"] = self.usable_for_primary
        return d


def _smooth(x: np.ndarray, fs: float, seconds: float) -> np.ndarray:
    n = max(1, int(round(seconds * fs)))
    return pd.Series(x).rolling(n, center=True, min_periods=1).mean().to_numpy()


def check_abp(x: np.ndarray, fs: float) -> ChannelQC:
    reasons = []
    sm = _smooth(x, fs, SMOOTH_S)
    lo, hi, std = float(sm.min()), float(sm.max()), float(x.std())
    if std < ABP_MIN_STD_MMHG:
        reasons.append(f"flat signal (std {std:.2f} mmHg)")
    if lo < ABP_LEVEL_MMHG[0] or hi > ABP_LEVEL_MMHG[1]:
        reasons.append(f"5-s level {lo:.0f}-{hi:.0f} mmHg outside {ABP_LEVEL_MMHG}")
    return ChannelQC(not reasons, reasons, {"smoothed_min": lo, "smoothed_max": hi, "std": std})


def check_bfv(x: np.ndarray) -> ChannelQC:
    reasons = []
    med = float(np.median(x))
    drop = float(np.mean(x < BFV_DROPOUT_CM_S))
    if not BFV_LEVEL_CM_S[0] <= med <= BFV_LEVEL_CM_S[1]:
        reasons.append(f"median {med:.1f} cm/s outside {BFV_LEVEL_CM_S}")
    if drop > BFV_MAX_DROPOUT_FRAC:
        reasons.append(f"{drop:.0%} of samples below {BFV_DROPOUT_CM_S:.0f} cm/s")
    return ChannelQC(not reasons, reasons, {"median": med, "dropout_frac": drop})


def heart_rate(ecg: np.ndarray, fs: float, t0: float) -> tuple[np.ndarray, np.ndarray]:
    """Beat times (s, absolute) and instantaneous HR (bpm) via XQRS at 250 Hz."""
    from scipy.signal import resample_poly
    from wfdb import processing

    factor = int(round(fs / 250.0))
    e = resample_poly(ecg, 1, factor) if factor > 1 else ecg
    q = processing.xqrs_detect(e, fs / factor, verbose=False)
    if len(q) < 3:
        return np.array([]), np.array([])
    t = q / (fs / factor) + t0
    hr = 60.0 / np.diff(t)
    ok = (hr >= HR_PLAUSIBLE_BPM[0]) & (hr <= HR_PLAUSIBLE_BPM[1])
    return t[1:][ok], hr[ok]


def subject_qc(sid: str, group: str, table_row: dict | None, root=ds.DEFAULT_DIR) -> TiltQC:
    rec = ds.load_tilt_record(sid, root)
    fs = rec["fs"]
    pulses = ds.marker_pulses(rec["marker"], fs)
    tilt = ds.find_first_tilt(pulses, table_row)
    names = ("abp_mmhg", "bfv_r_cm_s", "bfv_l_cm_s")
    if tilt["source"] is None:
        miss = ChannelQC(False, ["first tilt not identified from markers"])
        return TiltQC(sid, group, len(pulses), tilt, None, None, {c: miss for c in names})

    on = tilt["onset_s"]
    a = max(0, int((on + WINDOW_S[0]) * fs))
    b = min(len(rec["t_s"]), int((on + WINDOW_S[1]) * fs))
    w = {k: rec[k][a:b] for k in names + ("ecg_mv",)}
    channels = {
        "abp_mmhg": check_abp(w["abp_mmhg"], fs),
        "bfv_r_cm_s": check_bfv(w["bfv_r_cm_s"]),
        "bfv_l_cm_s": check_bfv(w["bfv_l_cm_s"]),
    }
    t, hr = heart_rate(w["ecg_mv"], fs, a / fs)
    pre = hr[(t > on - 60) & (t < on)]
    post = hr[(t > on + 15) & (t < on + 60)]
    return TiltQC(
        sid, group, len(pulses), tilt,
        float(np.median(pre)) if len(pre) else None,
        float(np.median(post)) if len(post) else None,
        channels,
    )


def run(root=ds.DEFAULT_DIR) -> list[TiltQC]:
    status = ds.verify(root, ("description", "tilt_day2"))
    bad = [n for n, ok in status.items() if not ok]
    if bad:
        raise ds.DatasetIntegrityError(f"{len(bad)} files missing or modified, e.g. {bad[:3]}")
    table = ds.load_marker_table(root)
    groups = ds.load_groups(root)
    return [
        subject_qc(sid, groups.get(sid, "unknown"), table.get(sid), root)
        for sid in ds.available_tilt_subjects(root)
    ]


def rules() -> dict:
    return {
        "sampling_rate_hz": ds.TILT_DAY2_FS_HZ,
        "mca_cm_s_per_v": ds.MCA_CM_S_PER_V,
        "tilt_duration_range_s": ds.TILT_DURATION_RANGE_S,
        "window_s": WINDOW_S,
        "smooth_s": SMOOTH_S,
        "abp_level_mmhg": ABP_LEVEL_MMHG,
        "abp_min_std_mmhg": ABP_MIN_STD_MMHG,
        "bfv_level_cm_s": BFV_LEVEL_CM_S,
        "bfv_dropout_cm_s": BFV_DROPOUT_CM_S,
        "bfv_max_dropout_frac": BFV_MAX_DROPOUT_FRAC,
    }


def _mark(c: ChannelQC) -> str:
    return "ok" if c.usable else "✗ " + "; ".join(c.reasons)


def _fmt(x, nd=1) -> str:
    return "—" if x is None else f"{x:.{nd}f}"


def to_markdown(results: list[TiltQC]) -> str:
    primary = [r for r in results if r.usable_for_primary]
    by_group: dict[str, int] = {}
    for r in primary:
        by_group[r.group] = by_group.get(r.group, 0) + 1
    hr_up = [r for r in primary if r.hr_pre_bpm and r.hr_post_bpm and r.hr_post_bpm > r.hr_pre_bpm]
    lines = [
        "# QC report: Cerebral Vasoregulation in Diabetes — day-2 head-up tilt",
        "",
        f"Records: {len(results)}. First tilt identified: "
        f"{sum(r.tilt['source'] is not None for r in results)}. "
        f"Primary analysis set (tilt + ABP + ≥1 BFV): **{len(primary)}** "
        f"({', '.join(f'{g} {n}' for g, n in sorted(by_group.items()))}).",
        "",
        f"Timing check (not used for selection): HR rose after tilt onset in "
        f"{len(hr_up)} of {len(primary)} primary subjects.",
        "",
        "| Subject | Group | Pulses | Tilt source | Onset [s] | Duration [s] | HR pre→post | ABP | BFV R | BFV L | Primary |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        t = r.tilt
        ch = r.channels
        lines.append(
            f"| {r.subject} | {r.group} | {r.n_marker_pulses} | {t['source'] or '—'} | "
            f"{_fmt(t['onset_s'])} | {_fmt(t['duration_s'])} | "
            f"{_fmt(r.hr_pre_bpm, 0)}→{_fmt(r.hr_post_bpm, 0)} | "
            f"{_mark(ch['abp_mmhg'])} | {_mark(ch['bfv_r_cm_s'])} | {_mark(ch['bfv_l_cm_s'])} | "
            f"{'**yes**' if r.usable_for_primary else 'no'} |"
        )
    lines += ["", "## Rules", "", "```json", json.dumps(rules(), indent=2), "```", "",
              "Sampling-rate and BFV-calibration corrections are documented in "
              "`src/neuroflight/biomedical/datasets/vasoreg.py` and `data/README.md`.",
              "", "---", "", ATTRIBUTION, ""]
    return "\n".join(lines)


def write(results: list[TiltQC], out_dir) -> tuple[Path, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "dataset": {"slug": ds.DATASET_SLUG, "version": ds.VERSION, "doi": ds.DOI},
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "neuroflight_version": __version__,
        "rules": rules(),
        "primary_subjects": [r.subject for r in results if r.usable_for_primary],
        "subjects": [r.to_dict() for r in results],
        "attribution": ATTRIBUTION,
    }
    j, m = out / "vasoreg_tilt_qc.json", out / "vasoreg_tilt_qc.md"
    j.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    m.write_text(to_markdown(results), encoding="utf-8")
    return j, m
