"""The punch style: short-form pacing studied from a reference trading short.

Opt-in on top of the motion upgrade (`prod.fx = True` and `prod.punch = True`).
What it changes, all in the overlay layer, so scenes keep drawing as before:

* a headline band: one short line per beat (the cue's `head`), very large,
  coloured by meaning (`tone`: white, green, red, amber), changing every one
  to three seconds and fading up from dim as it lands;
* punch captions: the narration shown two to four words at a time, large and
  bold; words light as they are spoken; claim figures (the caption's **bold**)
  in amber;
* a mood wash: the whole set tints green or red (the cue's `mood`) and eases
  between moods, so the turn of a story is felt before it is read. Like the
  bloom, it is weighted by darkness: palette colours stay exact.
"""

from __future__ import annotations

import re

import numpy as np

from . import captions
from .core import GREEN, RED, WHITE, Canvas, ease_out, ramp, window

AMBER = "#FFC53D"
TONES = {"white": WHITE, "green": GREEN, "red": RED, "amber": AMBER}
MOODS = {"green": (18, 70, 40), "red": (80, 18, 26), "none": (0, 0, 0)}
WASH = 0.85  # strength of the mood wash at the top of the frame

HEAD_Y = 214.0
HEAD_W = 470.0
HEAD_MAX = 34.0
CAP_Y = 700.0
CAP_SIZE = 25.0
CHUNK = 4  # words per caption chunk, at most


def chunks(caption: str) -> list[list[tuple[str, bool]]]:
    """The caption in groups of at most CHUNK words, broken after punctuation."""
    out: list[list[tuple[str, bool]]] = [[]]
    for w, bold in captions.parse(caption):
        out[-1].append((w, bold))
        if len(out[-1]) >= CHUNK or re.search(r"[.,;:!?—]$", w):
            out.append([])
    return [c for c in out if c]


def chunk_times(caption: str, starts: list[float], seconds: float) -> list[float]:
    """When each chunk begins, seconds into its cue (from the word starts)."""
    n = len(captions.parse(caption))
    st = starts if len(starts) == n else [seconds * k / max(1, n) for k in range(n)]
    out, k = [], 0
    for c in chunks(caption):
        out.append(st[k])
        k += len(c)
    return out


def draw_head(cv: Canvas, now: float, text: str, tone: str, t0: float, t1: float) -> None:
    a = window(now, t0, t1, 0.16, 0.08)
    if a <= 0:
        return
    land = ease_out(ramp(now, t0, 0.35))
    size = min(HEAD_MAX, HEAD_MAX * HEAD_W / max(1.0, cv.measure(text, "xb", HEAD_MAX)))
    col = TONES.get(tone, WHITE)
    cv.text(288, HEAD_Y + (1 - land) * 6, text, "xb", size, col, a * (0.35 + 0.65 * land), anchor="ms")


def draw_caption(cv: Canvas, now: float, caption: str, start: float, end: float, starts: list[float]) -> None:
    groups = chunks(caption)
    times = chunk_times(caption, starts, end - start)
    n_words = len(captions.parse(caption))
    st = starts if len(starts) == n_words else [(end - start) * k / max(1, n_words) for k in range(n_words)]
    k0 = 0
    for g, (grp, t) in enumerate(zip(groups, times, strict=True)):
        c0 = start + t
        c1 = start + times[g + 1] if g + 1 < len(groups) else end + 0.12
        if c0 - 0.04 <= now < c1:
            a = window(now, c0 - 0.04, c1, 0.06, 0.06)
            pop = ease_out(ramp(now, c0 - 0.04, 0.18))
            size = CAP_SIZE * (0.94 + 0.06 * pop)
            space = cv.measure(" ", "xb", size)
            widths = [cv.measure(w, "xb", size) for w, _ in grp]
            x = 288 - (sum(widths) + space * (len(grp) - 1)) / 2
            for j, ((w, bold), ww) in enumerate(zip(grp, widths, strict=True)):
                spoken = start + st[k0 + j] <= now + 0.04
                col = AMBER if bold else WHITE
                cv.text(x, CAP_Y, w, "xb", size, col, a * (1.0 if spoken else 0.42))
                x += ww + space
        k0 += len(grp)


def mood_at(now: float, spans: list[tuple[float, str]]) -> np.ndarray:
    """The wash colour at `now`: eases over 0.6 s into each cue's mood."""
    cur = np.array(MOODS["none"], float)
    for t0, m in spans:
        if now < t0:
            break
        g = ease_out(ramp(now, t0, 0.6))
        cur = cur + (np.array(MOODS.get(m, MOODS["none"]), float) - cur) * g
    return cur


def wash(frame: np.ndarray, colour: np.ndarray) -> np.ndarray:
    """Tint the dark set toward `colour`, strongest at the top, weighted by darkness."""
    if not colour.any():
        return frame
    h = frame.shape[0]
    y = np.linspace(0.0, 1.0, h)[:, None, None]
    grad = WASH * (0.35 + 0.65 * (1 - y) ** 1.4)
    dark = 1.0 - np.clip(frame.max(axis=2, keepdims=True) / 110.0, 0, 1)
    return frame + colour[None, None, :] * grad * dark


__all__ = ["AMBER", "chunks", "draw_caption", "draw_head", "mood_at", "wash"]
