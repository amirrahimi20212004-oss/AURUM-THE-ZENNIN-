"""Candles, views and levels.

The reference's price data cannot be recovered, so every chart here is an
illustrative path, generated deterministically from a seed and driven
through waypoints read off the reference frames (where it starts, where it
sweeps, where it reclaims, where it falls). On screen they are labelled as
illustrative. Each candle is its own object: open, high, low, close, a
position, a colour and an appear time.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .core import GREY, RED, WHITE, Canvas, clamp, ease_out


@dataclass
class Candle:
    o: float
    h: float
    l: float  # noqa: E741 - OHLC
    c: float

    @property
    def bull(self) -> bool:
        return self.c >= self.o


def path(
    waypoints: list[tuple[int, float]], seed: int, vol: float, n: int | None = None
) -> np.ndarray:
    """Closes that pass exactly through each waypoint, with a Brownian
    bridge between them so the path wanders like price rather than a ruler."""
    rng = np.random.default_rng(seed)
    n = n or waypoints[-1][0] + 1
    out = np.zeros(n)
    for (i0, p0), (i1, p1) in zip(waypoints, waypoints[1:], strict=False):
        m = i1 - i0
        steps = rng.normal(0, vol, m)
        walk = np.concatenate([[0], np.cumsum(steps)])
        bridge = walk - np.linspace(0, 1, m + 1) * walk[-1]
        out[i0 : i1 + 1] = np.linspace(p0, p1, m + 1) + bridge
    return out


def candles(
    closes: np.ndarray,
    seed: int,
    wick: float,
    body_noise: float = 0.0,
    overrides: dict[int, dict] | None = None,
) -> list[Candle]:
    rng = np.random.default_rng(seed + 1)
    out = []
    prev = closes[0] - (closes[1] - closes[0])
    for i, c in enumerate(closes):
        o = prev + rng.normal(0, body_noise)
        hi = max(o, c) + abs(rng.normal(0, wick))
        lo = min(o, c) - abs(rng.normal(0, wick))
        cd = {"o": o, "h": hi, "l": lo, "c": c}
        if overrides and i in overrides:
            cd.update(overrides[i])
            cd["h"] = max(cd["h"], cd["o"], cd["c"])
            cd["l"] = min(cd["l"], cd["o"], cd["c"])
        out.append(Candle(cd["o"], cd["h"], cd["l"], cd["c"]))
        prev = cd["c"]
    return out


@dataclass
class View:
    """Maps (candle index, price) onto a screen rectangle in reference px."""

    x0: float
    y0: float
    x1: float
    y1: float
    i0: float
    i1: float
    p0: float  # price at the bottom edge
    p1: float  # price at the top edge

    def X(self, i: float) -> float:  # noqa: N802
        return self.x0 + (i - self.i0) / (self.i1 - self.i0) * (self.x1 - self.x0)

    def Y(self, p: float) -> float:  # noqa: N802
        return self.y1 - (p - self.p0) / (self.p1 - self.p0) * (self.y1 - self.y0)

    @property
    def slot(self) -> float:
        return (self.x1 - self.x0) / (self.i1 - self.i0)


def lerp_view(a: View, b: View, t: float) -> View:
    t = clamp(t)
    f = lambda u, v: u + (v - u) * t  # noqa: E731
    return View(
        f(a.x0, b.x0),
        f(a.y0, b.y0),
        f(a.x1, b.x1),
        f(a.y1, b.y1),
        f(a.i0, b.i0),
        f(a.i1, b.i1),
        f(a.p0, b.p0),
        f(a.p1, b.p1),
    )


@dataclass
class Series:
    """Candles plus when each one appears (final seconds)."""

    bars: list[Candle]
    times: list[float] = field(default_factory=list)

    def schedule(self, first: int, last: int, t0: float, t1: float) -> None:
        if not self.times:
            self.times = [float("inf")] * len(self.bars)
        n = max(1, last - first)
        for k, i in enumerate(range(first, last + 1)):
            self.times[i] = t0 + (t1 - t0) * k / n


def draw(
    cv: Canvas,
    s: Series,
    v: View,
    now: float,
    a: float = 1.0,
    develop: float = 0.10,
    body: float = 0.62,
    wick_w: float = 0.9,
    clip: tuple[float, float] | None = None,
    bear: str = RED,
    bull: str = WHITE,
    bull_fill: float = 0.0,
    fade_in: float = 0.08,
) -> None:
    """Draw every candle whose time has come. A new candle develops: its body
    grows from the open to the close and its wicks extend, over `develop`
    seconds (illustrative data, so the forming bar is a design choice and is
    documented as such)."""
    lo_x, hi_x = clip if clip else (v.x0 - 30, v.x1 + 30)
    half = max(0.6, v.slot * body / 2)
    for i, (bar, t) in enumerate(zip(s.bars, s.times, strict=True)):
        if now < t:
            continue
        x = v.X(i)
        if x < lo_x or x > hi_x:
            continue
        p = ease_out((now - t) / develop) if develop > 0 else 1.0
        al = a * clamp((now - t) / fade_in) if fade_in > 0 else a
        c = bar.o + (bar.c - bar.o) * p
        hi = max(bar.o, c) + (bar.h - max(bar.o, bar.c)) * p
        lo = min(bar.o, c) - (min(bar.o, bar.c) - bar.l) * p
        col = bull if c >= bar.o else bear
        cv.line(
            [(x, v.Y(hi)), (x, v.Y(lo))],
            col,
            al * (0.85 if col == bull else 0.95),
            wick_w,
        )
        top, bot = v.Y(max(bar.o, c)), v.Y(min(bar.o, c))
        if bot - top < 0.8:
            bot = top + 0.8
        if col == bull:
            cv.rect(x - half, top, x + half, bot, bull, al * bull_fill)
            cv.frame_rect(
                x - half, top, x + half, bot, bull, al * 0.9, w=max(0.55, wick_w * 0.75)
            )
        else:
            cv.rect(x - half, top, x + half, bot, bear, al * 0.92)


def level(
    cv: Canvas,
    v: View,
    price: float,
    col: str,
    now: float,
    t0: float,
    a: float = 1.0,
    wipe: float = 0.5,
    x_from: float | None = None,
    x_to: float | None = None,
    w: float = 0.9,
) -> float:
    """A horizontal level that wipes in left to right. Returns its y."""
    y = v.Y(price)
    xa = v.x0 if x_from is None else x_from
    xb = v.x1 if x_to is None else x_to
    g = ease_out(clamp((now - t0) / wipe)) if wipe > 0 else float(now >= t0)
    if g > 0:
        cv.line([(xa, y), (xa + (xb - xa) * g, y)], col, a, w)
    return y


def ring(
    cv: Canvas,
    x: float,
    y: float,
    now: float,
    t0: float,
    col: str = WHITE,
    a: float = 1.0,
    r: float = 4.5,
) -> None:
    """The reference's sweep marker: a thin ring that pops in with a slight overshoot."""
    p = clamp((now - t0) / 0.25)
    if p <= 0:
        return
    s = 1 + 0.35 * (1 - ease_out(p))
    cv.ring(x, y, r * s, col, a * ease_out(p), 0.9)


__all__ = [
    "GREY",
    "Candle",
    "Series",
    "View",
    "candles",
    "draw",
    "lerp_view",
    "level",
    "path",
    "ring",
]
