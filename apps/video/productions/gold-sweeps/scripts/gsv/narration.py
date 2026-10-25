"""Narration: one WAV per cue, from a licensed local voice or a human take.

If assets/audio/narration/human/<cue>.wav exists it is used as-is (drop in
a recorded voice-over and re-render; timing follows it automatically).
Otherwise the line is synthesised locally by the engine the script names
in `voice.engine`:

* "festival": cmu_us_slt_arctic_hts (EST-2003 / BSD-3: any purpose), at a
  uniform rate. Intelligible, but audibly synthetic.
* "kokoro": Kokoro-82M (Apache-2.0 weights), a neural voice that sounds
  natural, run on the CPU through kokoro-onnx. The model is not in the
  repository; scripts/fetch_voice.py downloads it into productions/.models/
  and records its hashes.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 48_000
MODELS = Path(
    os.environ.get(
        "AURUM_VOICE_MODELS", Path(__file__).resolve().parents[3] / ".models"
    )
)


def _trim(a: np.ndarray, floor: float = 0.02, pad: float = 0.03) -> np.ndarray:
    loud = np.nonzero(np.abs(a) > floor * (np.abs(a).max() or 1.0))[0]
    if not len(loud):
        return a
    p = int(pad * SR)
    return a[max(0, loud[0] - p) : loud[-1] + p]


def read(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w:
        assert w.getframerate() == SR and w.getsampwidth() == 2, path
        a = (
            np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64)
            / 32768
        )
        if w.getnchannels() == 2:
            a = a.reshape(-1, 2).mean(axis=1)
    return a


def write(path: Path, a: np.ndarray) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())


def synthesise(text: str, rate: float, out: Path) -> None:
    raw = out.with_suffix(".raw.wav")
    subprocess.run(
        [
            "text2wave",
            "-eval",
            "(voice_cmu_us_slt_arctic_hts)",
            "-eval",
            f'(set! hts_engine_params (append hts_engine_params (list \'("-r" {rate}))))',
            "-o",
            str(raw),
        ],
        input=text.encode(),
        check=True,
        capture_output=True,
    )
    res = out.with_suffix(".48k.wav")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(raw),
            "-ac",
            "1",
            "-ar",
            str(SR),
            str(res),
        ],
        check=True,
    )
    write(out, _trim(read(res)))
    raw.unlink()
    res.unlink()


_KOKORO = None


def _kokoro():
    global _KOKORO
    if _KOKORO is None:
        from kokoro_onnx import Kokoro

        model, voices = (
            MODELS / "kokoro" / "model.onnx",
            MODELS / "kokoro" / "voices.npz",
        )
        if not (model.exists() and voices.exists()):
            raise SystemExit(
                f"Kokoro voice model not found in {model.parent}. "
                "Run gold-sweeps/scripts/fetch_voice.py (it needs access to huggingface.co)."
            )
        _KOKORO = Kokoro(str(model), str(voices))
    return _KOKORO


def synthesise_kokoro(text: str, voice: str, speed: float, out: Path) -> None:
    samples, sr = _kokoro().create(text, voice=voice, speed=speed, lang="en-us")
    raw = out.with_suffix(".raw.wav")
    with wave.open(str(raw), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
    res = out.with_suffix(".48k.wav")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(raw),
            "-ac",
            "1",
            "-ar",
            str(SR),
            "-af",
            "aresample=resampler=soxr",
            str(res),
        ],
        check=True,
    )
    write(out, _trim(read(res)))
    raw.unlink()
    res.unlink()


def build(script_path: Path, audio_dir: Path) -> dict[str, dict]:
    """Return cue id -> {path, seconds, source}. Cached by text, voice and rate."""
    script = json.loads(script_path.read_text())
    v = script["voice"]
    engine = v.get("engine", "festival")
    human = audio_dir / "human"
    audio_dir.mkdir(parents=True, exist_ok=True)
    out: dict[str, dict] = {}
    for cue in script["cues"]:
        text = cue.get("speak") or cue["caption"].replace("**", "")
        h = human / f"{cue['id']}.wav"
        if h.exists():
            a = read(h)
            out[cue["id"]] = {"path": str(h), "seconds": len(a) / SR, "source": "human"}
            continue
        if engine == "kokoro":
            tag, source = (
                f"kokoro|{v['voice']}|{v['speed']}",
                f"kokoro-82m {v['voice']}",
            )
        else:
            tag, source = f"slt_hts|{v['rate']}", "festival cmu_us_slt_arctic_hts"
        key = hashlib.sha256(f"{text}|{tag}".encode()).hexdigest()[:10]
        path = audio_dir / f"{cue['id']}-{key}.wav"
        if not path.exists():
            for old in audio_dir.glob(f"{cue['id']}-*.wav"):
                old.unlink()
            if engine == "kokoro":
                synthesise_kokoro(text, v["voice"], float(v["speed"]), path)
            else:
                synthesise(text, v["rate"], path)
        a = read(path)
        out[cue["id"]] = {
            "path": str(path),
            "seconds": round(len(a) / SR, 4),
            "source": source,
        }
    return out
