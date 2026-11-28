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
