"""Produce the dataset QC report (JSON + Markdown) for the orthostatic dataset.

The report contains only per-subject summary statistics under the dataset's
pseudonymous IDs; no raw samples are written. It is a derived work of a
CC BY-NC-SA 4.0 dataset and carries that attribution.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from neuroflight import __version__
from neuroflight.biomedical import qc
from neuroflight.biomedical.datasets import orthostat as ds

ATTRIBUTION = (
    f"Derived from Eke A, Mukli P, Stylianou O, Hartmann A. Two-tiered response of "
    f"cardiorespiratory-cerebrovascular networks to orthostatic challenge (v{ds.VERSION}). "
    f"PhysioNet, 2021. doi:{ds.DOI}. Licensed CC BY-NC-SA 4.0; this summary is shared "
    f"under the same licence."
)


def run(root: str | Path = ds.DEFAULT_DIR) -> list[qc.SubjectQC]:
    hashes = ds.verify(root)
    bad = [n for n, ok in hashes.items() if not ok]
    if bad or len(hashes) != len(ds.SHA256):
        raise ds.DatasetIntegrityError(
            f"dataset incomplete or modified (bad={bad}); run `neuroflight-data verify`"
        )
    results = []
    for s in ds.ALL_SUBJECTS:
        df = ds.load_subject(s, root)
        stand = ds.find_stand_time(ds.load_markers(s, root))
        results.append(qc.subject_qc(s, df, stand, s in ds.EXCLUDED_BY_AUTHORS))
    return results


def _mark(c: qc.ChannelQC) -> str:
    return "ok" if c.usable else "✗ " + "; ".join(c.reasons)


def to_markdown(results: list[qc.SubjectQC]) -> str:
    primary = [r.subject for r in results if r.usable_for_primary]
    lines = [
        "# QC report: PhysioNet orthostatic dataset v1.0",
        "",
        f"Primary analysis set (ABP + ≥1 BFV usable): **{len(primary)} of "
        f"{len(results)}** — subjects {', '.join(primary) or 'none'}.",
        "",
        "| Subject | Author-excluded | Stand marker [s] | Max gap [s] | ABP | BFV right | BFV left | Primary |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        stand = f"{r.stand_t_s:.1f}" if r.stand_t_s is not None else "—"
        gap = f"{r.max_gap_s:.2f}" if r.max_gap_s is not None else "—"
        ch = r.channels
        lines.append(
            f"| {r.subject} | {'yes' if r.excluded_by_authors else 'no'} | {stand} | {gap} | "
            f"{_mark(ch['abp_mmhg'])} | {_mark(ch['bfv_r_cm_s'])} | {_mark(ch['bfv_l_cm_s'])} | "
            f"{'**yes**' if r.usable_for_primary else 'no'} |"
        )
    lines += [
        "",
        "## Rules",
        "",
        "Applied to the window "
        f"[{qc.WINDOW_S[0]:+.0f} s, {qc.WINDOW_S[1]:+.0f} s] around the stand-up marker "
        "(marker in 1840–1885 s closest to 1860 s; marker codes are inconsistent across "
        "subjects so time is used).",
        "",
        "```json",
        json.dumps(qc.rules(), indent=2),
        "```",
        "",
        "Rules were fixed after a visual exploratory inspection of the raw "
        "signals and before any modelling. Sensitivity analyses that relax them "
        "(e.g. keeping subject 04, whose ABP falls to ~28 mmHg during the stand, "
        "most likely a tonometer motion artefact) must be reported separately.",
        "",
        "---",
        "",
        ATTRIBUTION,
        "",
    ]
    return "\n".join(lines)


def write(results: list[qc.SubjectQC], out_dir: str | Path) -> tuple[Path, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "dataset": {"slug": ds.DATASET_SLUG, "version": ds.VERSION, "doi": ds.DOI},
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "neuroflight_version": __version__,
        "rules": qc.rules(),
        "primary_subjects": [r.subject for r in results if r.usable_for_primary],
        "subjects": [r.to_dict() for r in results],
        "attribution": ATTRIBUTION,
    }
    jpath = out / "orthostat_qc.json"
    mpath = out / "orthostat_qc.md"
    jpath.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    mpath.write_text(to_markdown(results), encoding="utf-8")
    return jpath, mpath
