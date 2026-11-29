"""Pinned local Qwen model weights (GGUF) for CPU inference with llama.cpp.

Weights come from the official Qwen organisation, first from Hugging Face at
a fixed revision, then from Qwen's official ModelScope repository if the
Hugging Face CDN is unreachable (as happened on the development network).
Whatever the source, the file must match the SHA-256 pinned from Hugging
Face, so the bytes are identical. Stored under ``models/`` (not committed).
Licence: Apache-2.0 (per the model card).
"""

from __future__ import annotations

from pathlib import Path

from neuroflight.biomedical.datasets._fetch import fetch_verified

MODELS = {
    "qwen3-1.7b-q8_0": {
        "repo": "Qwen/Qwen3-1.7B-GGUF",
        "revision": "90862c4b9d2787eaed51d12237eafdfe7c5f6077",
        "file": "Qwen3-1.7B-Q8_0.gguf",
        "sha256": "061b54daade076b5d3362dac252678d17da8c68f07560be70818cace6590cb1a",
        "license": "Apache-2.0",
    },
    "qwen3-4b-q4_k_m": {
        "repo": "Qwen/Qwen3-4B-GGUF",
        "revision": "bc640142c66e1fdd12af0bd68f40445458f3869b",
        "file": "Qwen3-4B-Q4_K_M.gguf",
        "sha256": "7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5",
        "license": "Apache-2.0",
    },
}
DEFAULT_DIR = Path("models")


def path_for(name: str, root: str | Path = DEFAULT_DIR) -> Path:
    return Path(root) / MODELS[name]["file"]


def sources(name: str) -> list[str]:
    m = MODELS[name]
    return [f"https://huggingface.co/{m['repo']}/resolve/{m['revision']}/",
            f"https://modelscope.cn/models/{m['repo']}/resolve/master/"]


def fetch(name: str, root: str | Path = DEFAULT_DIR, progress=None) -> Path:
    """Download (or verify an existing copy) with SHA-256 check; tries each source."""
    m = MODELS[name]
    last = None
    for base in sources(name):
        try:
            fetch_verified(base, {m["file"]: m["sha256"]}, Path(root), progress=progress)
            return path_for(name, root)
        except OSError as e:  # network failure: try the next official source
            last = e
    raise last


if __name__ == "__main__":
    import sys

    print(fetch(sys.argv[1] if len(sys.argv) > 1 else "qwen3-1.7b-q8_0"))
