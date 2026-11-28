"""PhysioNet "Cerebral Vasoregulation in Diabetes" v1.0.0 (Novak et al., 2020).

DOI: 10.13026/m40k-4758. Licence: CC BY 4.0.

86 adults aged 55-75 (49 control, 31 DM, 6 DMOH). Signals are WFDB records
sampled at 1000 Hz. Day-2 head-up tilt records (``s####DB``) contain
marker, ECG, finger ABP waveform (Finapres), right/left MCA BFV waveforms,
radial flow, respiration and end-tidal O2/CO2, recorded during supine rest,
Valsalva, hyperventilation, CO2 rebreathing and two 80 degree tilts.

File integrity: the dataset's ``SHA256SUMS.txt`` is itself pinned below, so
every selected file is verified against a hash chain fixed in this code.
Raw files live under ``data/raw/`` and are never committed.
"""

from __future__ import annotations

import urllib.request
from pathlib import Path

from neuroflight.biomedical.datasets._fetch import (
    DatasetIntegrityError,
    fetch_verified,
    sha256_file,
)

DATASET_SLUG = "cerebral-vasoreg-diabetes"
VERSION = "1.0.0"
DOI = "10.13026/m40k-4758"
LICENSE_NAME = "CC BY 4.0"
BASE_URL = f"https://physionet.org/files/{DATASET_SLUG}/{VERSION}/"
DEFAULT_DIR = Path("data/raw") / DATASET_SLUG / VERSION

SUMS_FILE = "SHA256SUMS.txt"
SUMS_SHA256 = "eefe0a32e829bd45cc80359f41e94da17135af37d95d63810da1ab2684b0c0d9"

_CONVERTED = "Data/Labview/Converted/"
SUBSETS: dict[str, tuple[str, ...]] = {
    "description": ("Data_Description/", "LICENSE.txt", "GE-71_Protocol.pdf"),
    "tilt_day2": (_CONVERTED + "Head-up-tilt_Day2/",),
    "tilt_day1": (_CONVERTED + "Head-up-tilt_Day1/",),
    "sit_to_stand": (_CONVERTED + "Sit-to-stand/",),
}
DEFAULT_SUBSETS = ("description", "tilt_day2")


def parse_sums(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in text.splitlines():
        if line.strip():
            digest, name = line.split(maxsplit=1)
            out[name.strip()] = digest
    return out


def _load_sums(root: Path, opener) -> dict[str, str]:
    fetch_verified(BASE_URL, {SUMS_FILE: SUMS_SHA256}, root, opener=opener)
    return parse_sums((root / SUMS_FILE).read_text())


def select(sums: dict[str, str], subsets: tuple[str, ...]) -> dict[str, str]:
    unknown = set(subsets) - set(SUBSETS)
    if unknown:
        raise ValueError(f"unknown subsets {sorted(unknown)}; choose from {sorted(SUBSETS)}")
    prefixes = tuple(p for s in subsets for p in SUBSETS[s])
    return {n: d for n, d in sums.items() if n.startswith(prefixes)}


def download(
    root: str | Path = DEFAULT_DIR,
    subsets: tuple[str, ...] = DEFAULT_SUBSETS,
    *,
    accept_license: bool = False,
    opener=urllib.request.urlopen,
    progress=None,
) -> Path:
    if not accept_license:
        raise PermissionError(
            f"Dataset licence is {LICENSE_NAME} "
            f"(https://physionet.org/content/{DATASET_SLUG}/{VERSION}/); "
            "pass accept_license=True (CLI: --accept-license) to download."
        )
    root = Path(root)
    files = select(_load_sums(root, opener), subsets)
    fetch_verified(BASE_URL, files, root, opener=opener, progress=progress)
    return root


def verify(root: str | Path = DEFAULT_DIR, subsets: tuple[str, ...] = DEFAULT_SUBSETS) -> dict[str, bool | None]:
    """{file: True/False, or None when missing} for the selected subsets."""
    root = Path(root)
    sums_path = root / SUMS_FILE
    if not sums_path.exists() or sha256_file(sums_path) != SUMS_SHA256:
        raise DatasetIntegrityError(f"{SUMS_FILE} missing or modified; re-run download")
    files = select(parse_sums(sums_path.read_text()), subsets)
    return {
        n: (sha256_file(root / n) == d) if (root / n).exists() else None
        for n, d in files.items()
    }


# ---------------------------------------------------------------------------
# Day-2 head-up tilt records: loading with verified corrections
# ---------------------------------------------------------------------------
# Findings from inspecting all 57 records (see data/README.md):
#
# 1. Sampling rate. Headers declare 1000 Hz, but the dataset's own channel
#    table states 500 Hz for day-2 records, and only 500 Hz gives
#    physiological heart rates (XQRS median HR / study summary HR = 1.07,
#    n=49; 1000 Hz would give ~2.1), 5-min tilts (marker spacing ~308 s)
#    and 3-min hyperventilation. TILT_DAY2_FS_HZ overrides the header.
# 2. MCA BFV channels are analogue-output volts, not cm/s. Their baseline
#    means relate to the study's summary values by a constant 41.0 cm/s/V
#    (43 of 49 subjects within 40.7-41.7; the 6 exceptions have rounded,
#    apparently hand-entered summary values). Absolute BFV therefore
#    carries a calibration assumption; relative change is scale-free.
# 3. ABP (Finapres, finger) and end-tidal CO2 are already in mmHg.

TILT_DAY2_DIR = _CONVERTED + "Head-up-tilt_Day2/"
TILT_DAY2_FS_HZ = 500.0
HEADER_FS_HZ = 1000.0
MCA_CM_S_PER_V = 41.0
MARKER_DEBOUNCE_S = 2.0
TILT_DURATION_RANGE_S = (280.0, 400.0)  # protocol: 5-min tilt


def _subject_id(sid: str) -> str:
    sid = sid.strip().upper()
    if not (len(sid) == 5 and sid[0] == "S" and sid[1:].isdigit()):
        raise ValueError(f"subject id must look like 'S0030', got {sid!r}")
    return sid


def tilt_record_path(sid: str, root: str | Path = DEFAULT_DIR) -> Path:
    sid = _subject_id(sid)
    return Path(root) / TILT_DAY2_DIR / f"s{sid[1:]}DB"


def available_tilt_subjects(root: str | Path = DEFAULT_DIR) -> list[str]:
    d = Path(root) / TILT_DAY2_DIR
    return sorted("S" + p.name[1:5] for p in d.glob("s*DB.hea"))


def load_tilt_record(sid: str, root: str | Path = DEFAULT_DIR, channels=None) -> dict:
    """Load a day-2 record with corrected sampling rate and calibrated units.

    Returns ``{"fs": 500.0, "t_s": array, <channel>: array, ...}`` with
    channels ``marker``, ``ecg_mv``, ``abp_mmhg``, ``bfv_r_cm_s``,
    ``bfv_l_cm_s``, ``co2_mmhg`` (or the subset requested by raw name).
    """
    import numpy as np
    import wfdb

    names = {
        "marker": "marker", "ecg": "ecg_mv", "abp": "abp_mmhg",
        "mcar": "bfv_r_cm_s", "mcal": "bfv_l_cm_s", "co2": "co2_mmhg",
    }
    raw = list(channels) if channels else list(names)
    rec = wfdb.rdrecord(str(tilt_record_path(sid, root)), channel_names=raw)
    if not np.isclose(rec.fs, HEADER_FS_HZ):
        raise DatasetIntegrityError(
            f"{sid}: header fs {rec.fs} Hz differs from the documented {HEADER_FS_HZ} Hz; "
            "the 500 Hz correction may not apply"
        )
    out: dict = {"fs": TILT_DAY2_FS_HZ}
    for i, name in enumerate(rec.sig_name):
        x = rec.p_signal[:, i].astype(float)
        if name in ("mcar", "mcal"):
            x = x * MCA_CM_S_PER_V
        out[names.get(name, name)] = x
    out["t_s"] = np.arange(rec.sig_len) / TILT_DAY2_FS_HZ
    return out


def marker_pulses(marker, fs: float = TILT_DAY2_FS_HZ) -> list[float]:
    """Rising edges of the marker channel (s), merging edges < 2 s apart."""
    import numpy as np

    m = np.asarray(marker)
    onsets = np.flatnonzero((m[1:] > 0.5) & (m[:-1] <= 0.5)) / fs
    keep: list[float] = []
    for t in onsets:
        if not keep or t - keep[-1] > MARKER_DEBOUNCE_S:
            keep.append(float(t))
    return keep


def load_marker_table(root: str | Path = DEFAULT_DIR) -> dict[str, dict]:
    """Per-subject marker ordinals from GE-71_Head-up-tilt-Day2_Markers_per_subject.csv.

    The header repeats names ("End", "Hypo", "Tilt"), so columns are read by
    position. Values are 1-based ordinals of marker pulses; 0 = absent.
    """
    import csv

    path = Path(root) / "Data_Description" / "GE-71_Head-up-tilt-Day2_Markers_per_subject.csv"
    table: dict[str, dict] = {}
    with open(path, newline="", encoding="latin-1") as fh:
        for row in csv.reader(fh):
            if not row or not row[0].strip().upper().startswith("S0"):
                continue

            def num(i: int) -> int | None:
                v = row[i].strip() if i < len(row) else ""
                return int(v) if v.isdigit() and int(v) > 0 else None

            table[row[0].strip().upper()] = {
                "group": row[1].strip(),
                "tilt1": num(15),
                "tilt1_end": num(16),
                "tilt2": num(18),
                "tilt2_end": num(19),
                "notes": row[20].strip() if len(row) > 20 else "",
            }
    return table


def find_first_tilt(pulses: list[float], table_row: dict | None) -> dict:
    """Locate the first (plain) 80-degree tilt.

    Rule, fixed before any modelling:
    1. Use the marker table's ordinals when present and the resulting tilt
       lasts 280-400 s (protocol: 5 min).
    2. Otherwise, if the record has exactly 14 pulses (the modal protocol,
       where tilt = pulse 10 and its end = pulse 11), use that when the
       duration check passes.
    3. Otherwise the tilt is not identified.
    Physiological responses are deliberately not used for selection.
    """
    lo, hi = TILT_DURATION_RANGE_S

    def candidate(k: int, source: str) -> dict | None:
        if 1 <= k < len(pulses):
            dur = pulses[k] - pulses[k - 1]
            if lo <= dur <= hi:
                return {"onset_s": pulses[k - 1], "end_s": pulses[k],
                        "duration_s": dur, "source": source, "ordinal": k}
        return None

    if table_row and table_row.get("tilt1"):
        c = candidate(table_row["tilt1"], "marker_table")
        if c:
            return c
    if len(pulses) == 14:
        c = candidate(10, "modal_14_pulse")
        if c:
            return c
    return {"onset_s": None, "end_s": None, "duration_s": None, "source": None, "ordinal": None}


def load_groups(root: str | Path = DEFAULT_DIR) -> dict[str, str]:
    """Subject -> group ('Control', 'DM', 'DMOH') from GE-71_Files_Per_Subject.csv."""
    import csv

    path = Path(root) / "Data_Description" / "GE-71_Files_Per_Subject.csv"
    with open(path, newline="", encoding="latin-1") as fh:
        return {
            r["Subject ID"].strip().upper(): r["Group"].strip()
            for r in csv.DictReader(fh)
            if r.get("Subject ID", "").strip()
        }
