"""Burned-in captions in the reference's style: one phrase at a time,
centred at y~678 (reference px), SemiBold, figures in ExtraBold."""

from __future__ import annotations

import re

from .core import WHITE, Canvas, window

CX = 288.0
BASE = 684.0
LEADING = 25.0
MAX_W = 450.0
SIZE = 21.0


def parse(caption: str) -> list[tuple[str, bool]]:
    """'on **85 percent** of days' -> [(word, bold), ...]"""
    out: list[tuple[str, bool]] = []
    for k, part in enumerate(re.split(r"\*\*", caption)):
        for w in part.split():
            if out and re.fullmatch(r"[.,;:!?\u2014]+", w):
                prev, bold = out[-1]
                out[-1] = (
                    prev + w,
                    bold,
                )  # '51 percent' + '.' -> '51 percent.' (keeps the bold)
            else:
                out.append((w, k % 2 == 1))
    return out


def draw(
    cv: Canvas, caption: str, now: float, t_in: float, t_out: float, lit: float | None = None
) -> None:
    """`lit`, when given, is how many words have been spoken: those draw in full,
    the rest dimmed, so the caption fills in with the voice (karaoke)."""
    a = window(now, t_in, t_out - 0.14, 0.12, 0.14)
    if a <= 0:
        return
    words = parse(caption)
    space = cv.measure(" ", "sb", SIZE)
    lines: list[list[tuple[str, bool, float]]] = [[]]
    width = 0.0
    for w, bold in words:
        ww = cv.measure(w, "xb" if bold else "sb", SIZE)
        if lines[-1] and width + space + ww > MAX_W:
            lines.append([])
            width = 0.0
        width += (space if lines[-1] else 0) + ww
        lines[-1].append((w, bold, ww))
    k = 0
    for n, line in enumerate(lines[:2]):
        total = sum(ww for _, _, ww in line) + space * (len(line) - 1)
        x = CX - total / 2
        for w, bold, ww in line:
            on = 1.0 if lit is None else 0.38 + 0.62 * max(0.0, min(1.0, lit - k))
            cv.text(x, BASE + n * LEADING, w, "xb" if bold else "sb", SIZE, WHITE, a * on)
            x += ww + space
            k += 1
