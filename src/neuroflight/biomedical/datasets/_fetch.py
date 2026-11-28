"""Shared helpers: download files and verify them against pinned SHA-256."""

from __future__ import annotations

import hashlib
import time
import urllib.request
from collections.abc import Callable, Mapping
from pathlib import Path


class DatasetIntegrityError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_verified(
    base_url: str,
    files: Mapping[str, str],
    root: Path,
    *,
    opener: Callable = urllib.request.urlopen,
    retries: int = 4,
    backoff_s: float = 2.0,
    progress: Callable[[int, int, str], None] | None = None,
) -> None:
    """Download ``files`` ({relative path: sha256}) from ``base_url`` into ``root``.

    Files already present with the right hash are skipped. Transient network
    errors are retried with linear backoff; a hash mismatch deletes the
    partial file and raises ``DatasetIntegrityError``.
    """
    root.mkdir(parents=True, exist_ok=True)
    total = len(files)
    for i, (name, digest) in enumerate(files.items(), 1):
        dest = root / name
        if dest.exists() and sha256_file(dest) == digest:
            if progress:
                progress(i, total, f"ok (cached) {name}")
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".part")
        for attempt in range(1, retries + 1):
            try:
                with opener(base_url + name, timeout=60) as resp, open(tmp, "wb") as fh:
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
        if progress:
            progress(i, total, f"downloaded {name}")
