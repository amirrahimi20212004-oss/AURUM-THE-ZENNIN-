"""Original sound design, matched to the measured reference.

Measured reference: speech ~-19 dBFS; a continuous low pad 12-18 dB under
the voice with energy at 35-60 Hz and ~100 Hz, changing chord every 2-4 s;
sparse transition accents; integrated loudness -19 LUFS.

Everything here is synthesised (seeded), so there is no third-party audio.
The final mix is loudness-normalised in two passes to -16 LUFS integrated,
true peak at most -1.5 dBTP, which suits TikTok, Reels and Shorts.
"""

from __future__ import annotations

import json
import subprocess
import wave
from pathlib import Path

import numpy as np

from .narration import SR
from .narration import read as read_wav

TARGET_LUFS = -16.0
TRUE_PEAK = -1.5


def _t(sec: float) -> np.ndarray:
    return np.arange(int(sec * SR)) / SR


def _hz(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def _lp_noise(n: int, cutoff: float, rng: np.random.Generator) -> np.ndarray:
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    spec *= 1 / (1 + (f / cutoff) ** 4)
    out = np.fft.irfft(spec, n)
    return out / (np.abs(out).max() or 1)


# A minor, low and slow: Am9 - Fmaj7 - Cadd9 - G6 (original voicing)
CHORDS = [
    (33, 45, 52, 59, 60),
    (29, 41, 48, 55, 57),
    (36, 48, 55, 62, 64),
    (31, 43, 50, 55, 59),
]
CHORD_SECONDS = 3.2


def bed(seconds: float) -> np.ndarray:
    n = int(seconds * SR)
    out = np.zeros(n)
    t0 = 0.0
    k = 0
    while t0 < seconds:
        notes = CHORDS[k % len(CHORDS)]
        length = min(CHORD_SECONDS + 1.6, seconds - t0)
        tt = _t(length)
        env = np.minimum(1, tt / 1.2) * np.minimum(1, (length - tt) / 1.4)
        pad = np.zeros_like(tt)
        for j, m in enumerate(notes):
            f = _hz(m)
            amp = 1.0 if j == 0 else 0.34 / j**0.5
            for det in (-0.07, 0.07):
                pad += amp * np.sin(2 * np.pi * f * 2 ** (det / 12) * tt + j)
        sub = 0.9 * np.sin(
            2 * np.pi * _hz(notes[0] - 12 if notes[0] > 36 else notes[0]) * tt
        )
        i0 = int(t0 * SR)
        seg = (pad * 0.5 + sub) * env
        out[i0 : i0 + len(seg)] += seg[: n - i0]
        t0 += CHORD_SECONDS
        k += 1
    out /= np.abs(out).max() or 1
    fade = np.minimum(1, _t(seconds) / 0.25) * np.minimum(
        1, (seconds - _t(seconds)) / 1.5
    )
    return out * fade


def whoosh(rng: np.random.Generator, dur: float = 0.7) -> np.ndarray:
    n = int(dur * SR)
    tt = _t(dur)
    env = np.sin(np.pi * np.clip(tt / dur, 0, 1)) ** 2.2
    lo = _lp_noise(n, 900, rng)
    hi = _lp_noise(n, 4000, rng)
    mix = lo * (1 - tt / dur) + hi * (tt / dur) * 0.5  # rising brightness
    return mix * env


def impact(rng: np.random.Generator) -> np.ndarray:
    tt = _t(1.4)
    body = np.sin(2 * np.pi * (34 + 46 * np.exp(-tt * 7)) * tt) * np.exp(-tt * 3.2)
    air = _lp_noise(len(tt), 700, rng) * np.exp(-tt * 14) * 0.25
    return body + air


def build(prod, out: Path, work: Path, impacts: list[float] | None = None) -> dict:
    tl = prod.timeline
    n = int((tl.duration + 0.3) * SR)
    voice = np.zeros(n)
    for c in tl.all_cues():
        a = read_wav(Path(prod.narration[c.id]["path"]))
        a = a / (np.abs(a).max() or 1) * 0.6
        i0 = int(c.start * SR)
        voice[i0 : i0 + len(a)] += a[: n - i0]
    # duck the bed under speech (100 Hz envelope, smoothed)
    hop = SR // 100
    frames = n // hop
    env = np.sqrt((voice[: frames * hop].reshape(frames, hop) ** 2).mean(axis=1))
    talk = (env > 0.01).astype(float)
    talk = np.clip(
        np.convolve(talk, np.hanning(41) / np.hanning(41).sum(), mode="same") * 1.5,
        0,
        1,
    )
    duck = np.interp(np.arange(n) / hop, np.arange(frames), talk)
    music = bed(n / SR) * (0.16 - 0.085 * duck)
    rng = np.random.default_rng(8)
    fx = np.zeros(n)
    events = []
    for p in prod.placements[:-1]:  # a soft whoosh into every dissolve
        t = p.t_out - 0.05
        w = whoosh(rng) * 0.11
        i0 = int((t - 0.35) * SR)
        if 0 <= i0 < n:
            fx[i0 : i0 + len(w)] += w[: n - i0]
            events.append({"t": round(t, 2), "kind": "whoosh"})
    K = prod.K
    beats = impacts if impacts is not None else [K(8.33), K(51.0), K(58.0)]
    for t, kind in ((b, "impact") for b in beats):
        h = impact(rng) * 0.22
        i0 = int(t * SR)
        fx[i0 : i0 + len(h)] += h[: n - i0]
        events.append({"t": round(t, 2), "kind": kind})
    left = voice + music + fx + 0.03 * np.roll(music, 300)
    right = voice + music + fx - 0.03 * np.roll(music, 300)
    stereo = np.stack([left, right], axis=1)
    raw = work / "mix_raw.wav"
    with wave.open(str(raw), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(stereo, -1, 1) * 32767).astype("<i2").tobytes())
    # two-pass loudness normalisation
    first = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(raw),
            "-af",
            f"loudnorm=I={TARGET_LUFS}:TP={TRUE_PEAK}:LRA=7:print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stderr
    m = json.loads(first[first.rindex("{") :])
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(raw),
            "-af",
            f"loudnorm=I={TARGET_LUFS}:TP={TRUE_PEAK}:LRA=7:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true",
            "-ar",
            str(SR),
            str(out),
        ],
        check=True,
    )
    raw.unlink()
    return {"events": events, "loudnorm_first_pass": m}
