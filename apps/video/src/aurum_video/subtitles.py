"""Subtitle cues, word timings and SRT.

With narration, a scene's speech window is the measured length of its
audio clip. Without it, the window is estimated from reading speed, so a
silent video still reads at a natural pace. Either way the cue text is the
narration exactly as resolved from claims — subtitles never paraphrase.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from .story import Storyboard

LEAD_IN = 0.25  # seconds from scene start to first word
READ_CPS = 15.5  # characters per second for silent videos (UNVALIDATED)
MAX_CUE_CHARS = 30


@dataclass(frozen=True)
class Word:
    text: str
    start: float
    end: float


@dataclass(frozen=True)
class Cue:
    index: int
    start: float
    end: float
    text: str
    words: tuple[Word, ...]


def chunk(text: str, limit: int = MAX_CUE_CHARS) -> list[str]:
    """Split into short cues, preferring sentence and clause boundaries."""
    out: list[str] = []
    for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
        words, cur = sentence.split(), ""
        for w in words:
            trial = f"{cur} {w}".strip()
            # never strand a number at the end of a cue ("aims for 10 / times")
            glued = (
                bool(cur)
                and any(ch.isdigit() for ch in cur.split()[-1])
                and len(trial) <= limit + 12
            )
            if len(trial) > limit and cur and not glued:
                out.append(cur)
                cur = w
            else:
                cur = trial
            if cur.endswith((",", ";", ":")) and len(cur) > limit * 0.55:
                out.append(cur)
                cur = ""
        if cur:
            out.append(cur)
    return out


def speech_windows(
    board: Storyboard, spoken: Mapping[str, float] | None
) -> dict[str, tuple[float, float]]:
    """scene id -> (start, length) of its narration, in video time."""
    out = {}
    for s in board.scenes:
        if not s.narration:
            continue
        length = (
            spoken[s.spec.id]
            if spoken and s.spec.id in spoken
            else len(s.narration) / READ_CPS
        )
        length = min(length, s.duration - LEAD_IN - 0.15)
        out[s.spec.id] = (s.start + LEAD_IN, max(0.5, length))
    return out


def build_cues(
    board: Storyboard, spoken: Mapping[str, float] | None = None
) -> list[Cue]:
    cues: list[Cue] = []
    windows = speech_windows(board, spoken)
    for s in board.scenes:
        if s.spec.id not in windows:
            continue
        start, length = windows[s.spec.id]
        pieces = chunk(s.narration)
        weights = [len(p) + 2 for p in pieces]
        total = sum(weights)
        t = start
        for p, wgt in zip(pieces, weights, strict=True):
            d = length * wgt / total
            ws = p.split()
            ww = [len(w) + 1 for w in ws]
            wt = t
            words = []
            for w, k in zip(ws, ww, strict=True):
                wd = d * k / sum(ww)
                words.append(Word(w, round(wt, 3), round(wt + wd, 3)))
                wt += wd
            cues.append(
                Cue(len(cues) + 1, round(t, 3), round(t + d, 3), p, tuple(words))
            )
            t += d
    return cues


def _ts(seconds: float) -> str:
    ms = round(seconds * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(cues: list[Cue], path: Path) -> None:
    blocks = [f"{c.index}\n{_ts(c.start)} --> {_ts(c.end)}\n{c.text}\n" for c in cues]
    path.write_text("\n".join(blocks), encoding="utf-8")


def active(cues: list[Cue], t: float) -> Cue | None:
    for c in cues:
        if c.start <= t < c.end + 0.12:
            return c
    return None
