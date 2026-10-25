"""Audio: narration, a music bed and sound effects, all made locally.

Nothing here is downloaded. The music and effects are synthesised from
sine waves and seeded noise, so there is no licence to clear and the same
storyboard always produces the same waveform. Narration uses a local voice
whose licence permits commercial use: festival's CMU ARCTIC `slt` HTS voice
(EST/BSD), else `espeak-ng`. macOS `say` is available only when asked for by
name: Apple licenses its system voices for personal, non-commercial use, so
it must not narrate a published video. With no voice, the video is
narration-free and the subtitles carry the script.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
import wave
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import numpy.typing as npt

from .story import Storyboard
from .subtitles import LEAD_IN

SR = 48_000
Wave = npt.NDArray[np.float64]


# --- narration ---------------------------------------------------------------------------


def speakable(text: str) -> str:
    """What a TTS engine should read for a subtitle line. Same words; only
    symbols a synthesiser mispronounces are spelled out."""
    s = text.replace("−", "minus ").replace("×", " times ")
    s = re.sub(r"(\d)R\b", r"\1 R", s)
    s = re.sub(r"\bbps\b", "basis points", s)
    s = re.sub(r"\bP(\d)", r"P \1", s)
    s = s.replace("·", ",")
    return s


@dataclass(frozen=True)
class Voice:
    backend: str  # "festival" | "espeak-ng" | "say" | "none"
    voice: str = ""
    rate: int = 0

    @staticmethod
    def detect(preference: str = "auto") -> Voice:
        if preference == "none":
            return Voice("none")
        if preference in ("auto", "festival") and shutil.which("text2wave"):
            return Voice(
                "festival", "cmu_us_slt_arctic_hts", 120
            )  # rate in % of normal
        if preference == "say" and sys.platform == "darwin" and shutil.which("say"):
            # personal, non-commercial use only (Apple's licence); never chosen by "auto"
            return Voice("say", "Samantha", 182)
        if preference in ("auto", "espeak-ng") and shutil.which("espeak-ng"):
            return Voice("espeak-ng", "en-us", 178)
        if preference not in ("auto",):
            raise RuntimeError(
                f"narration backend {preference!r} is not available here"
            )
        return Voice("none")

    def synthesise(self, text: str, out: Path) -> Wave:
        if self.backend == "none":
            raise RuntimeError("no narration backend")
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / ("n.aiff" if self.backend == "say" else "n.wav")
            if self.backend == "festival":
                subprocess.run(
                    [
                        "text2wave",
                        "-eval",
                        f"(voice_{self.voice})",
                        "-eval",
                        "(set! hts_engine_params (append hts_engine_params "
                        f'(list \'("-r" {self.rate / 100}))))',
                        "-o",
                        str(raw),
                    ],
                    input=speakable(text).encode(),
                    check=True,
                    capture_output=True,
                )
                cmd = []
            elif self.backend == "say":
                cmd = [
                    "say",
                    "-v",
                    self.voice,
                    "-r",
                    str(self.rate),
                    "-o",
                    str(raw),
                    speakable(text),
                ]
            else:
                cmd = [
                    "espeak-ng",
                    "-v",
                    self.voice,
                    "-s",
                    str(self.rate),
                    "-w",
                    str(raw),
                    speakable(text),
                ]
            if cmd:
                subprocess.run(cmd, check=True, capture_output=True)
            ffmpeg = shutil.which("ffmpeg")
            if ffmpeg is None:
                raise RuntimeError("ffmpeg is required to resample narration")
            subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-loglevel",
                    "error",
                    "-i",
                    str(raw),
                    "-ac",
                    "1",
                    "-ar",
                    str(SR),
                    str(out),
                ],
                check=True,
            )
        return trim(read_wav(out))


def trim(clip: Wave, floor: float = 0.02, pad: float = 0.03) -> Wave:
    """Cut the leading and trailing silence TTS engines add. Subtitle
    windows are sized from clip length, so silence would make every
    caption run late (measured: espeak-ng adds ~0.29 s at the end)."""
    loud = np.nonzero(np.abs(clip) > floor * (np.max(np.abs(clip)) or 1.0))[0]
    if not len(loud):
        return clip
    p = int(pad * SR)
    return clip[max(0, loud[0] - p) : min(len(clip), loud[-1] + p)]


def read_wav(path: Path) -> Wave:
    with wave.open(str(path), "rb") as w:
        n, ch, width = w.getnframes(), w.getnchannels(), w.getsampwidth()
        if w.getframerate() != SR or width != 2:
            raise ValueError(f"{path}: expected {SR} Hz 16-bit")
        data = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float64) / 32768.0
    return data.reshape(-1, ch).mean(axis=1) if ch > 1 else data


def write_wav(path: Path, stereo: Wave) -> None:
    pcm = (np.clip(stereo, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def narrate(board: Storyboard, voice: Voice, workdir: Path) -> dict[str, Wave]:
    clips: dict[str, Wave] = {}
    for s in board.scenes:
        if s.narration:
            clips[s.spec.id] = voice.synthesise(
                s.narration, workdir / f"narration-{s.spec.id}.wav"
            )
    return clips


# --- synthesis ---------------------------------------------------------------------------


def _t(seconds: float) -> Wave:
    return np.arange(int(seconds * SR)) / SR


def _env(n: int, attack: float, release: float) -> Wave:
    e = np.ones(n)
    a, r = int(attack * SR), int(release * SR)
    if a:
        e[: min(a, n)] = np.linspace(0, 1, min(a, n))
    if r:
        e[max(0, n - r) :] *= np.linspace(1, 0, n - max(0, n - r))
    return e


def _lowpassed_noise(n: int, cutoff: float, rng: np.random.Generator) -> Wave:
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    spec *= 1 / (1 + (f / cutoff) ** 4)
    out = np.fft.irfft(spec, n)
    peak = np.max(np.abs(out)) or 1.0
    return np.asarray(out / peak, dtype=np.float64)


def _hz(midi: float) -> float:
    return float(440.0 * 2 ** ((midi - 69) / 12))


# A slow, dark progression: Dm9 · Bbmaj7 · Fmaj7 · C(add9). Original, generated.
PROGRESSION: tuple[tuple[int, ...], ...] = (
    (50, 57, 60, 64, 65),
    (46, 53, 57, 60, 62),
    (41, 53, 57, 60, 64),
    (48, 55, 60, 62, 67),
)
BPM = 84


def music(seconds: float, seed: int = 812) -> Wave:
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    out = np.zeros(n)
    bar = 4 * 60 / BPM
    chord_len = 2 * bar
    k = 0
    start = 0.0
    while start < seconds:
        notes = PROGRESSION[k % len(PROGRESSION)]
        length = min(chord_len + 1.5, seconds - start)
        tt = _t(length)
        pad = np.zeros_like(tt)
        for j, m in enumerate(notes):
            f = _hz(m)
            for det in (-0.12, 0.12):
                ff = f * 2 ** (det / 12)
                pad += (
                    np.sin(2 * np.pi * ff * tt) + 0.25 * np.sin(4 * np.pi * ff * tt)
                ) / (1 + 0.6 * j)
        pad *= _env(len(tt), 1.4, 1.5) * (0.85 + 0.15 * np.sin(2 * np.pi * 0.11 * tt))
        i0 = int(start * SR)
        out[i0 : i0 + len(pad)] += pad[: n - i0]
        start += chord_len
        k += 1
    out /= np.max(np.abs(out)) or 1.0
    out *= 0.55
    # a soft low pulse on each beat and a whisper of hats on the off-beats
    beat = 60 / BPM
    kick_t = _t(0.42)
    kick = np.sin(2 * np.pi * (52 + 40 * np.exp(-kick_t * 18)) * kick_t) * np.exp(
        -kick_t * 9
    )
    hat = _lowpassed_noise(int(0.05 * SR), 9000, rng) * np.exp(-_t(0.05) * 90)
    b = 0
    while b * beat < seconds:
        i0 = int(b * beat * SR)
        seg = kick[: max(0, n - i0)]
        out[i0 : i0 + len(seg)] += 0.32 * seg
        ih = int((b + 0.5) * beat * SR)
        if ih < n:
            seg = hat[: n - ih]
            out[ih : ih + len(seg)] += 0.05 * seg
        b += 1
    fade = _env(n, 1.2, 2.0)
    return np.asarray(out * fade, dtype=np.float64)


def sfx_whoosh(rng: np.random.Generator) -> Wave:
    n = int(0.55 * SR)
    noise = _lowpassed_noise(n, 2400, rng)
    tt = _t(0.55)
    env = np.sin(np.pi * np.clip(tt / 0.55, 0, 1)) ** 2
    return np.asarray(noise * env * 0.5, dtype=np.float64)


def sfx_tick() -> Wave:
    tt = _t(0.03)
    return np.sin(2 * np.pi * 2300 * tt) * np.exp(-tt * 220) * 0.35


def sfx_impact(rng: np.random.Generator) -> Wave:
    tt = _t(0.9)
    boom = np.sin(2 * np.pi * (38 + 60 * np.exp(-tt * 6)) * tt) * np.exp(-tt * 4.5)
    hit = _lowpassed_noise(len(tt), 1200, rng) * np.exp(-tt * 18) * 0.4
    return (boom + hit) * 0.7


@dataclass(frozen=True)
class SfxEvent:
    t: float
    kind: str


def sfx_events(board: Storyboard) -> list[SfxEvent]:
    """Effects cued to the storyboard: a whoosh on each cut, an impact on
    the twist and the verdict, ticks while counters run."""
    ev: list[SfxEvent] = []
    for i, s in enumerate(board.scenes):
        if i:
            ev.append(SfxEvent(max(0.0, s.start - 0.18), "whoosh"))
        if s.spec.role in ("twist", "conclusion"):
            ev.append(SfxEvent(s.start + 0.15, "impact"))
        if s.spec.component == "exit_counter":
            for row in range(3):
                t0 = s.start + 0.6 + 0.45 * row
                for k in range(14):
                    ev.append(SfxEvent(t0 + 1.5 * (k / 14) ** 1.6, "tick"))
    return ev


def mix(
    board: Storyboard,
    narration: Mapping[str, Wave],
    music_level: float = 0.16,
    duck_to: float = 0.07,
    sfx_level: float = 0.5,
) -> Wave:
    n = int(board.duration * SR) + SR // 10
    voice = np.zeros(n)
    for s in board.scenes:
        clip = narration.get(s.spec.id)
        if clip is None:
            continue
        i0 = int((s.start + LEAD_IN) * SR)
        seg = clip[: max(0, n - i0)]
        voice[i0 : i0 + len(seg)] += seg / (np.max(np.abs(clip)) or 1.0) * 0.9
    bed = music(n / SR)[:n]
    # duck the bed under speech, with a smoothed envelope
    if narration:
        # speech envelope at 100 Hz, smoothed, then stretched back to audio rate
        hop = SR // 100
        frames = len(voice) // hop
        energy = np.sqrt((voice[: frames * hop].reshape(frames, hop) ** 2).mean(axis=1))
        talking = (energy > 0.01).astype(np.float64)
        kernel = np.hanning(33)
        talking = np.clip(
            np.convolve(talking, kernel / kernel.sum(), mode="same") * 1.6, 0, 1
        )
        env = np.interp(np.arange(n) / hop, np.arange(frames), talking)
        gain = music_level - (music_level - duck_to) * env
    else:
        gain = np.full(n, music_level * 1.4)
    rng = np.random.default_rng(1)
    fx = np.zeros(n)
    for e in sfx_events(board):
        clip = {
            "whoosh": sfx_whoosh(rng),
            "tick": sfx_tick(),
            "impact": sfx_impact(rng),
        }[e.kind]
        i0 = int(e.t * SR)
        seg = clip[: max(0, n - i0)]
        fx[i0 : i0 + len(seg)] += seg
    mono = voice + bed * gain + fx * sfx_level
    mono = np.tanh(mono * 1.1) / np.tanh(1.1)  # gentle limiter
    # a little width for the bed only; voice stays centred
    left = mono + 0.02 * np.roll(bed, 240) * gain
    right = mono - 0.02 * np.roll(bed, 240) * gain
    return np.stack([left, right], axis=1)


def durations(clips: Mapping[str, Wave]) -> dict[str, float]:
    return {k: len(v) / SR for k, v in clips.items()}
