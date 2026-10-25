"""Scenes, written against the reference's own clock.

`K(t)` turns a reference time (seconds, measured from the reference) into
the final timeline. Every keyframe below is a reference time, so this file
reads alongside reference_analysis/storyboard.md.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from . import chart as ch
from .core import (
    GREEN,
    GREY,
    LEVEL,
    RED,
    WHITE,
    Canvas,
    clamp,
    ease_in_out,
    ease_out,
    fade_in,
    ramp,
    window,
)

Mapper = Callable[[float], float]
L, R = 52.0, 524.0  # reference content margins


def label(
    cv: Canvas,
    x: float,
    y: float,
    s: str,
    a: float,
    col: str = GREY,
    size: float = 5.6,
    anchor: str = "ls",
    tracking: float = 1.7,
    key: str = "sb",
) -> tuple[float, float, float, float]:
    return cv.text(x, y, s, key, size, col, a, anchor=anchor, tracking=tracking)


def rise(
    now: float, t0: float, dur: float = 0.32, dist: float = 5.0
) -> tuple[float, float]:
    """Opacity and upward drift for an entering element (reference grammar)."""
    p = fade_in(now, t0, dur)
    return p, (1 - p) * dist


# --- opening chart data ------------------------------------------------------------------
# Two illustrative days, as in the reference. Normalised price: that day's
# PDL = 0, PDH = 100.

WIDE_WAY = [
    (0, 22),
    (6, 48),
    (12, 76),
    (17, 100),
    (18, 103),
    (19, 96),
    (21, 91),
    (23, 99),
    (24, 104),
    (26, 94),
    (28, 90),
    (30, 97),
    (31, 102),
    (32, 96),
    (36, 70),
    (40, 40),
    (44, 10),
    (45, 2),
    (46, -3),
    (47, 3),
    (50, 15),
    (53, 20),
    (56, 24),
    (59, 22),
    (62, 30),
]
WIDE = ch.candles(
    ch.path(WIDE_WAY, seed=21, vol=1.6),
    seed=21,
    wick=1.5,
    body_noise=0.3,
    overrides={18: {"h": 105.5}, 24: {"h": 106.0}, 31: {"h": 104.8}, 46: {"l": -6.5}},
)
WIDE_MARKS = {
    18: "h",
    24: "h",
    31: "h",
    46: "l",
}  # small rings where an intraday extreme is taken

CLOSE_WAY = [
    (0, 4),
    (3, 14),
    (5, 10),
    (8, 34),
    (10, 30),
    (13, 58),
    (15, 55),
    (17, 78),
    (19, 95),
    (20, 103),
    (21, 104),
    (22, 102),
    (23, 95),
    (26, 80),
    (29, 62),
    (31, 40),
    (34, 34),
]
CLOSE = ch.candles(
    ch.path(CLOSE_WAY, seed=33, vol=3.0),
    seed=33,
    wick=2.6,
    body_noise=1.2,
    overrides={
        20: {"o": 96.0, "h": 117.0, "c": 103.0},
        23: {"o": 102.5, "c": 94.5, "l": 93.0},
    },
)
SWEEP_I, RECLAIM_I = 20, 23


def vw(
    y_hi: float,
    y_lo: float,
    x_at: tuple[float, float],
    spacing: float,
    hi: float = 100.0,
    lo: float = 0.0,
    box: tuple[float, float] = (230.0, 640.0),
) -> ch.View:
    """A view from what was measured on the reference frame: where two price
    levels sit on screen, which candle sits at which x, and the spacing."""
    per = (y_lo - y_hi) / (hi - lo)
    i_ref, x_ref = x_at
    i0 = i_ref - (x_ref - L) / spacing
    return ch.View(
        L,
        box[0],
        R,
        box[1],
        i0,
        i0 + (R - L) / spacing,
        lo - (box[1] - y_lo) / per,
        hi + (y_hi - box[0]) / per,
    )


def keyed(keys: list[tuple[float, ch.View]], now: float, ease=ease_in_out) -> ch.View:
    if now <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:], strict=False):
        if now <= t1:
            return ch.lerp_view(a, b, ease(ramp(now, t0, t1 - t0)))
    return keys[-1][1]


@dataclass
class Opening:
    """Reference S01 + S02 (0.00-11.30 s): wide day, push-in, close-up day,
    sweep, 92.1%, reclaim, 15 minutes. Views are the measured ones."""

    ref_in: float = 0.0
    ref_out: float = 11.30

    def wide_view(self, K: Mapper, now: float) -> ch.View:  # noqa: N803
        v_early = vw(355, 595, (0, 180), 4.8)
        v_full = vw(350, 525, (0, 128), 4.57)
        v_push = vw(300, 518, (32, 70), 8.2)
        v_late = vw(290, 519, (32, 60), 8.4)
        v_exit = vw(270, 560, (32, -40), 9.0)
        return keyed(
            [
                (K(1.6), v_early),
                (K(2.4), v_full),
                (K(4.05), v_full),
                (K(4.45), v_push),
                (K(4.85), v_late),
                (K(6.6), v_exit),
            ],
            now,
        )

    def close_view(self, K: Mapper, now: float) -> ch.View:  # noqa: N803
        v_in = vw(380, 650, (0, 56), 8.5)
        v_sweep = vw(385, 645, (20, 215), 10.0)
        v_pan = vw(375, 625, (20, 165), 9.0)
        v_end = vw(372, 622, (20, 105), 9.5)
        return keyed(
            [
                (K(5.0), v_in),
                (K(5.6), v_in),
                (K(6.6), v_sweep),
                (K(9.0), v_sweep),
                (K(9.7), v_pan),
                (K(10.9), v_end),
            ],
            now,
        )

    def draw(self, cv: Canvas, now: float, K: Mapper) -> None:  # noqa: N803
        # ---- the wide day ----
        wv = self.wide_view(K, now)
        ws = ch.Series(WIDE)
        ws.schedule(0, 17, K(0.30), K(1.15))
        ws.schedule(18, 31, K(1.36), K(2.85))
        ws.schedule(32, 46, K(2.90), K(3.70))
        ws.schedule(47, 53, K(3.76), K(4.05))
        ws.schedule(54, 62, K(4.40), K(4.95))
        a_wide = 1 - ease_in_out(ramp(now, K(4.95), 0.45))
        old_line = 1 - ease_in_out(ramp(now, K(6.9), 0.6))
        y_pdh = ch.level(cv, wv, 100, LEVEL, now, K(0.33), 0.95 * old_line, wipe=0.55)
        y_pdl = ch.level(cv, wv, 0, LEVEL, now, K(0.70), 0.95 * a_wide, wipe=0.6)
        a, dy = rise(now, K(0.55))
        label(
            cv,
            R,
            y_pdh - 10 + dy,
            "YESTERDAY'S HIGHEST PRICE",
            a * old_line * 0.9,
            GREY,
            5.0,
            anchor="rs",
            tracking=1.5,
        )
        label(
            cv,
            R,
            y_pdh - 3.5 + dy,
            "HIGH",
            a * old_line,
            GREEN,
            6.0,
            anchor="rs",
            tracking=1.6,
            key="b",
        )
        a, dy = rise(now, K(1.40))
        label(
            cv, L, y_pdl + 10 - dy, "LOW", a * a_wide, GREEN, 6.0, tracking=1.6, key="b"
        )
        label(
            cv,
            L,
            y_pdl + 18 - dy,
            "YESTERDAY'S LOWEST PRICE",
            a * a_wide * 0.9,
            GREY,
            5.0,
            tracking=1.5,
        )
        if a_wide > 0:
            ch.draw(
                cv,
                ws,
                wv,
                now,
                a_wide,
                develop=0.08,
                body=0.64,
                wick_w=1.0,
                bull_fill=0.18,
            )
            for i, side in WIDE_MARKS.items():
                if now >= ws.times[i]:
                    bar = WIDE[i]
                    y = wv.Y(bar.h) - 4 if side == "h" else wv.Y(bar.l) + 4
                    ch.ring(
                        cv,
                        wv.X(i),
                        y,
                        now,
                        ws.times[i] + 0.05,
                        GREEN,
                        0.9 * a_wide,
                        r=2.2,
                    )

        # ---- the close-up day ----
        cvw = self.close_view(K, now)
        cs = ch.Series(CLOSE)
        cs.schedule(0, 19, K(4.95), K(5.58))
        cs.schedule(SWEEP_I, SWEEP_I, K(5.63), K(5.63))
        cs.schedule(21, 22, K(6.80), K(7.50))
        cs.schedule(RECLAIM_I, RECLAIM_I, K(9.33), K(9.33))
        cs.schedule(24, 34, K(9.50), K(10.90))
        y_new = ch.level(cv, cvw, 100, LEVEL, now, K(4.60), 1.0, wipe=0.6)
        a, dy = rise(now, K(4.95))
        label(
            cv,
            L,
            y_new - 6.5 + dy,
            "YESTERDAY'S HIGHEST PRICE",
            a,
            GREEN,
            7.6,
            tracking=2.4,
            key="b",
        )
        ch.draw(
            cv, cs, cvw, now, 1.0, develop=0.10, body=0.64, wick_w=1.15, bull_fill=0.12
        )
        xs, ys = cvw.X(SWEEP_I), cvw.Y(CLOSE[SWEEP_I].h)
        ch.ring(cv, xs, ys - 13, now, K(5.67), WHITE, 1.0, r=5.0)
        a, dy = rise(now, K(6.0))
        label(
            cv,
            xs,
            ys - 27 + dy,
            "CROSSES",
            a,
            WHITE,
            9.4,
            anchor="ms",
            tracking=3.0,
            key="b",
        )
        if now >= K(9.33):
            g = ease_out(ramp(now, K(9.33), 0.5))
            xr, yr = cvw.X(RECLAIM_I) + cvw.slot * 0.3, cvw.Y(CLOSE[RECLAIM_I].c)
            xl, yl = 282.0, y_new
            cv.line(
                [(xr, yr), (xr + (xl - xr) * g, yr + (yl - yr) * g)],
                GREEN,
                0.6 * g,
                0.7,
            )
            cv.dot(xr, yr, 1.7, GREEN, g)
            a, dy = rise(now, K(9.45))
            label(
                cv,
                286,
                y_new - 2.5 + dy,
                "BACK INSIDE",
                a,
                GREEN,
                8.5,
                tracking=2.6,
                key="b",
            )
        a, dy = rise(now, K(10.40))
        label(
            cv,
            R,
            596 + dy,
            "BACK INSIDE YESTERDAY'S RANGE",
            a,
            GREY,
            5.7,
            anchor="rs",
            tracking=1.8,
        )

        # ---- headline block (S01) ----
        out = 1 - ease_in_out(ramp(now, K(3.95), 0.4))
        a, dy = rise(now, K(0.33))
        cv.text(L, 177 + dy, "IT LOOKS CONVINCING.", "xb", 21.5, WHITE, a * out)
        label(
            cv,
            R,
            173 + dy,
            "GOLD PRICES · 2019 — 2026",
            a * out,
            GREY,
            5.0,
            anchor="rs",
            tracking=1.6,
        )
        a, dy = rise(now, K(2.67))
        cv.text(L, 202 + dy, "BUT DOES IT PAY?", "xb", 21.5, GREY, a * out)

        # ---- hero statistic (S02) ----
        if now >= K(7.0):
            # fitted to the reference's samples: 32.9, 69.4, 85.7, 91.1, 92.1 % at 7.00-8.33 s
            p = ease_out(ramp(now, K(6.85), 1.45))
            a = fade_in(now, K(6.85), 0.15)
            cv.text(L, 204, f"{92.1 * p:.1f}%", "xb", 60.0, WHITE, a, tracking=-1.0)
            a, dy = rise(now, K(8.67))
            label(
                cv, L, 223 + dy, "CAME BACK INSIDE", a, GREY, 7.4, tracking=2.6
            )
        a, dy = rise(now, K(10.33))
        label(
            cv, R, 160 + dy, "TYPICALLY BACK WITHIN", a, GREY, 6.0, anchor="rs", tracking=2.2
        )
        cv.text(
            R, 184 + dy, "15 MINUTES", "xb", 22.0, WHITE, a, anchor="rs", tracking=1.6
        )


def frame_chrome(
    cv: Canvas, now: float, K: Mapper, duration: float
) -> None:
    """Header (as the reference's) and Aurum's attribution line."""
    a = fade_in(now, K(0.33), 0.35)
    out = 1 - ramp(now, duration - 0.5, 0.5)
    label(cv, L, 124, "AURUM", a * out, WHITE, 7.4, tracking=3.4, key="b")
    label(cv, R, 124, "GOLD", a * out, GREY, 7.4, anchor="rs", tracking=3.2)


def credit(cv: Canvas, now: float, t_in: float, t_out: float) -> None:
    a = window(now, t_in, t_out, 0.5, 0.4) * 0.9
    label(
        cv,
        288,
        650,
        "FIGURES: QUANTLAB STUDY, NOT VERIFIED BY AURUM  ·  ILLUSTRATIVE CHARTS",
        a,
        GREY,
        5.6,
        anchor="ms",
        tracking=1.2,
    )


__all__ = ["RED", "Opening", "clamp", "credit", "frame_chrome"]
