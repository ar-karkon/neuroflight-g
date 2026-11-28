"""Pinned local Qwen model weights (GGUF) for CPU inference with llama.cpp.

Weights are fetched from the official Qwen organisation on Hugging Face at a
fixed revision and verified by SHA-256. They are stored under ``models/``,
which is not committed. Licence: Apache-2.0 (per the model card).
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


def fetch(name: str, root: str | Path = DEFAULT_DIR, progress=None) -> Path:
    m = MODELS[name]
    base = f"https://huggingface.co/{m['repo']}/resolve/{m['revision']}/"
    fetch_verified(base, {m["file"]: m["sha256"]}, Path(root), progress=progress)
    return path_for(name, root)


if __name__ == "__main__":
    import sys

    print(fetch(sys.argv[1] if len(sys.argv) > 1 else "qwen3-1.7b-q8_0"))
