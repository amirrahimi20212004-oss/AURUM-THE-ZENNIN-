"""Download the series' neural narration voice into productions/.models/kokoro/.

    python scripts/fetch_voice.py

Kokoro-82M v1.0 (Apache-2.0), the ONNX export from onnx-community, full
precision. The voice packs are combined into voices.npz, the format
kokoro-onnx loads. The resolved commit and each file's SHA-256 go to
manifest.json, so a render can say exactly which voice made it.

Needs network access to huggingface.co (and its file host *.hf.co).
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np

REPO = "onnx-community/Kokoro-82M-v1.0-ONNX"
VOICES = ["af_heart", "af_bella", "am_michael", "bf_emma", "bm_george"]
OUT = Path(__file__).resolve().parents[2] / ".models" / "kokoro"


def get(path: str, dest: Path) -> str:
    url = f"https://huggingface.co/{REPO}/resolve/main/{path}"
    head = subprocess.run(
        ["curl", "-sSIL", url], capture_output=True, text=True, check=True
    ).stdout
    commit = next(
        (
            ln.split(":", 1)[1].strip()
            for ln in head.splitlines()
            if ln.lower().startswith("x-repo-commit:")
        ),
        "unknown",
    )
    subprocess.run(["curl", "-sSfL", "--retry", "4", "-o", str(dest), url], check=True)
    return commit


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    commit = get("onnx/model.onnx", OUT / "model.onnx")
    packs = {}
    for v in VOICES:
        tmp = OUT / f"{v}.bin"
        get(f"voices/{v}.bin", tmp)
        packs[v] = np.fromfile(tmp, dtype=np.float32).reshape(-1, 1, 256)
        tmp.unlink()
    np.savez(OUT / "voices.npz", **packs)
    manifest = {
        "model": "Kokoro-82M v1.0 (hexgrad), ONNX export",
        "repo": REPO,
        "commit": commit,
        "licence": "Apache-2.0",
        "files": {f: sha(OUT / f) for f in ("model.onnx", "voices.npz")},
        "voices": VOICES,
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    main()
