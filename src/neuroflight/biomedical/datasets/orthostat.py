"""PhysioNet "Two-tiered response of cardiorespiratory-cerebrovascular networks
to orthostatic challenge" v1.0 (Eke, Mukli, Stylianou, Hartmann, 2021).

DOI: 10.13026/73w7-x881

Facts recorded from the PhysioNet project page and README (2026-11-29):

* 10 healthy young adults recruited; subject 05 excluded by the authors
  (no transtemporal window for TCD) but its files are still published.
* Protocol: ~30 min seated rest, ~1 min stand-up, ~1 min sit-down.
  Markers at ~1800 s (end rest), ~1860 s (stand), ~1920 s (sit),
  ~1980 s (end).
* All channels were linearly resampled to **~3 Hz** from 100 Hz
  acquisition. ABP at 3 Hz is a resampled waveform, *not* beat-to-beat
  MAP; beat-level features cannot be recovered reliably.
* Columns: right/left MCA BFV (cm/s, calibrated), ABP (mmHg, calibrated,
  radial tonometry), respiration (uncalibrated), 48 raw NIRS intensities
  (16 channels x 850/730/805 nm), Time.
* Files ship with CC BY-NC-SA 4.0 (``LICENSE.txt``); the project page lists
  the PhysioNet Contributor Review Health Data License 1.5.0. Use is
  non-commercial; shared derivatives must keep attribution and ShareAlike.

Raw files are never committed to Git; they live under ``data/raw/``.
"""

from __future__ import annotations

import hashlib
import time
import urllib.request
from pathlib import Path

DATASET_SLUG = "cardioresp-response-orthostat"
VERSION = "1.0"
DOI = "10.13026/73w7-x881"
BASE_URL = f"https://physionet.org/files/{DATASET_SLUG}/{VERSION}/"
LICENSE_NAME = "CC BY-NC-SA 4.0 (file LICENSE.txt); page lists PhysioNet Contributor Review Health Data License 1.5.0"
DEFAULT_DIR = Path("data/raw") / DATASET_SLUG / VERSION

ALL_SUBJECTS = tuple(f"{i:02d}" for i in range(1, 11))
EXCLUDED_BY_AUTHORS = frozenset({"05"})
SUBJECTS = tuple(s for s in ALL_SUBJECTS if s not in EXCLUDED_BY_AUTHORS)

# Pinned from SHA256SUMS.txt of v1.0 (published 2021-05-17).
SHA256 = {
    "LICENSE.txt": "92905d58fa4b1d55f2ad00ece3a8282073565d228ce888a18274ca6e556e7361",
    "README.txt": "0fcd6b7130e0bcd5a303205f69bd397c700b0ed274875d015b9641ad6f155b2b",
    "channel_layout.png": "a4f95777cc816626c3969405da334ed82a14735cc150c8e90ebbe040a8f5ec8e",
    "subj01.csv": "211dd9c92431cedee6ace106c1eb81278c92cbec7b9b9c3a14abd9614bb37d7c",
    "subj01.marker.csv": "de1e38267e938b89bf5aa34e7c76baec48df5957bc354cc7018449cd6dc34d9c",
    "subj02.csv": "900042affe5ab0bc61a7e201382f4060b95412db1714af1277339c807832eaae",
    "subj02.marker.csv": "d216244d0a14b59930d6373af065488eb247d1b27c92d92ec424572bdd294e34",
    "subj03.csv": "9ad3124fdd12ebce485b4f7332e9f9998ab55866200170c13894b1ee248761a5",
    "subj03.marker.csv": "3f9344341c3e20df2ed97bfe9e02f0894c4cb3b40276ef81b94d4cd54b1b29da",
    "subj04.csv": "da70b67b055cf64b68bae9dd56cce8a27707f5a2f1b932b885b0550a8421de14",
    "subj04.marker.csv": "594f0607538ebd2bd224e2cffc44e4f5507065757190100ab84b389e90f7b362",
    "subj05.csv": "7681ebddbe8466f7c34919609e8aa00adf14f17e65e7c335215219baca11a91f",
    "subj05.marker.csv": "abe6692802e34f468b3056486e4194d2f60cf220be8fd277b0343bb5a98f8b2a",
    "subj06.csv": "0f10a58a7fd26045bc13f568cbd90a0f0a0735de1673bc0a519b2f1e18263a1c",
    "subj06.marker.csv": "bfae6a25df4c68d657436619c662b83e614be8b556b4eaaff081b74f961314cd",
    "subj07.csv": "4c784bfef693f5e1c2d3c29a3671ee493c2d10caad7601648ffc7e9ade68afb1",
    "subj07.marker.csv": "d43c8dbc0aaf7e192906f992c6084b8e094c808755bff7ce4b786ca70cee1533",
    "subj08.csv": "5b1a7fdcc9395fc991ed36b2633b002b01805af8c2cee77c94c24c11c1b0f3f5",
    "subj08.marker.csv": "835a4e18d9b8c1bf219c5781dd7415fcfd88ba0a4d1ba55600f2fbb11d45b5bc",
    "subj09.csv": "b0222175a60bf43f4c8fe7767c9ebafcb579d856c7222616e03eea2cffb399d2",
    "subj09.marker.csv": "4633b904580daf2664778914f01a3755d5932ddc066f429c82b9ae57a4be8600",
    "subj10.csv": "151945cd72fad63a2e526e64c91b04683ba40f0b4beb2d595e7a0466725a9a15",
    "subj10.marker.csv": "4fefbb0e33b9230b79d619067aa95e398353114781492998d8e2d031a374cca1",
}


class DatasetIntegrityError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(root: str | Path = DEFAULT_DIR) -> dict[str, bool]:
    """Return {filename: hash_ok} for every pinned file present under root."""
    root = Path(root)
    return {
        name: sha256_file(root / name) == digest
        for name, digest in SHA256.items()
        if (root / name).exists()
    }


def download(
    root: str | Path = DEFAULT_DIR,
    *,
    accept_license: bool = False,
    opener=urllib.request.urlopen,
    retries: int = 4,
    backoff_s: float = 2.0,
) -> Path:
    """Download all v1.0 files into ``root`` and verify SHA-256.

    ``accept_license=True`` must be passed explicitly: it records that the
    person running this has read and accepted the dataset licence
    (CC BY-NC-SA 4.0 / PhysioNet terms). Existing files with a correct hash
    are skipped; a file with a wrong hash is deleted and an error raised.
    """
    if not accept_license:
        raise PermissionError(
            "Read the dataset licence at "
            f"https://physionet.org/content/{DATASET_SLUG}/{VERSION}/ and pass "
            "accept_license=True (CLI: --accept-license) to download."
        )
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    for name, digest in SHA256.items():
        dest = root / name
        if dest.exists() and sha256_file(dest) == digest:
            continue
        tmp = dest.with_suffix(dest.suffix + ".part")
        for attempt in range(1, retries + 1):
            try:
                with opener(BASE_URL + name, timeout=60) as resp, open(tmp, "wb") as fh:
                    while chunk := resp.read(1 << 16):
                        fh.write(chunk)
                break
            except OSError:  # URLError, SSL EOF, connection reset, timeout
                tmp.unlink(missing_ok=True)
                if attempt == retries:
                    raise
                time.sleep(backoff_s * attempt)
        if sha256_file(tmp) != digest:
            tmp.unlink(missing_ok=True)
            raise DatasetIntegrityError(f"SHA-256 mismatch for {name}")
        tmp.replace(dest)
    return root
