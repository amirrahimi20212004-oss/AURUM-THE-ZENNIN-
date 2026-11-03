"""Episode 09's scenes: the shop that never closes, the relay, the toll.

Every keyframe is written against the narration line it illustrates. Every
figure is a claim from project/evidence.json (Aurum M90's 9,554,056 gold
quotes). Bar lengths are drawn from those claims. The shop's price tags, the
relay track and the field of tags are drawings of an idea and say so.
Components and easing are episode 01's (gsv), the motion is the upgrade's
(gsv/fx).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from gsv.core import GREEN, GREY, RED, WHITE, Canvas, ease_in_out, ease_out, fade_in, ramp
from gsv.fx import kinetic, spark
from gsv.punch import AMBER
from gsv.scenes import L, R, rise
from gsv.scenes import label as _label
from gsv.scenes2 import DARK_TRACK, background_chart, fit

from .data import E

HEAD_SIZE = 26.0
BIG = 1.4  # the punch style reads at phone size: bold labels and figures are drawn larger


def label(cv: Canvas, x: float, y: float, s: str, a: float, col: str = GREY, size: float = 5.6,
          anchor: str = "ls", tracking: float = 1.7, key: str = "sb"):
    return _label(cv, x, y, s, a, col, size * BIG if key == "b" else size, anchor, tracking, key)
SESSIONS = [("ASIA", "asia"), ("LONDON", "london"), ("BOTH", "overlap"), ("NEW YORK", "ny")]


def headline(cv: Canvas, now: float, lines: list[tuple[str, float, str]], y: float = 177.0, size: float = HEAD_SIZE) -> None:
    return  # the punch style's headline band (gsv/punch.py) carries the beat's words
    for text, t0, col in lines:
        kinetic(cv, now, L, y, text, t0, size, col, GREEN if col != GREEN else WHITE)
        y += size * 1.16


def tag(cv: Canvas, x: float, y: float, word: str, col: str, a: float, size: float = 6.4) -> None:
    """Episode 05's chip: a solid bar and white text."""
    cv.rect(x, y - size * 1.3, x + 3, y + size * 0.45, col, a)
    label(cv, x + 8, y, word, a, WHITE, size, tracking=1.2, key="b")


def illustration(cv: Canvas, a: float, y: float = 248.0) -> None:
    label(cv, R, y, "A DRAWING OF THE IDEA · ILLUSTRATION", a, GREY, 4.6, anchor="rs", tracking=1.2)


def price_tag(cv: Canvas, x: float, y: float, w: float, word: str, col: str, a: float, shake: float, now: float) -> None:
    dx = shake * 2.2 * np.sin(31 * now + x)
    cv.rect(x + dx, y, x + w + dx, y + 46, "#11151A", 0.95 * a)
    cv.frame_rect(x + dx, y, x + w + dx, y + 46, col, 0.9 * a, w=1.0)
    cv.dot(x + dx + 12, y + 12, 3.0, col, a)
    label(cv, x + dx + w / 2, y + 31, word, a, WHITE, 7.0, anchor="ms", tracking=1.4, key="b")


# =========================================================================================


@dataclass
class Hook:
    key: str = "hook"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        background_chart(cv, now, -4.0, 10.0, 0.22)
        g = ease_out(ramp(now, T("c02", 0.5), 1.8))
        if g > 0:
            v = E.value("ticks")
            txt = E["ticks"] if g >= 1 else f"{int(v * g):,}"
            cv.text(288, 400, txt, "xb", 48.0, WHITE, fade_in(now, T("c02", 0.5), 0.2), anchor="ms", tracking=-0.6)
            a, dy = rise(now, T("c02", 1.4))
            label(cv, 288, 426 + dy, f"REAL GOLD PRICES · {E['span']} · AURUM M90", a, GREY, 7.0, anchor="ms", tracking=1.6, key="b")


@dataclass
class Shop:
    key: str = "shop"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [("A SHOP THAT", T("c03", -0.1), WHITE), ("NEVER CLOSES.", T("c03", 0.5), GREEN)])
        illustration(cv, fade_in(now, T("c04", 0.0), 0.4) * (1 - fade_in(now, T("c06", 0.0), 0.3)))
        # the counter, lights always on
        a0 = fade_in(now, T("c03", 0.8), 0.4)
        cv.line([(L, 420), (R, 420)], GREY, 0.7 * a0, 0.8)
        for k in range(9):
            x = L + 12 + k * 58
            cv.dot(x, 274, 2.4, WHITE, a0 * (0.5 + 0.5 * np.sin(4 * now - k)))
        # two prices
        g1, dy1 = rise(now, T("c04", 0.8))
        g2, dy2 = rise(now, T("c04", 2.0))
        gap = ease_in_out(ramp(now, T("c05", 0.2), 0.8))
        w = 170.0
        xl = 288 - w - 8 - 30 * gap
        xr = 288 + 8 + 30 * gap
        price_tag(cv, xl, 320 + dy1, w, "WE BUY FROM YOU", WHITE, g1, 0.0, now)
        price_tag(cv, xr, 320 + dy2, w, "WE SELL TO YOU", WHITE, g2, 0.0, now)
        if gap > 0:
            x0, x1 = xl + w, xr
            cv.rect(x0 + 2, 336, x1 - 2, 350, GREEN, 0.9 * gap)
            spark(cv, (x0 + x1) / 2, 343, 1 - ramp(now, T("c05", 1.0), 0.5), now, 1.2)
            a, dy = rise(now, T("c05", 0.8))
            label(cv, 288, 396 + dy, "THE GAP = THE TOLL YOU PAY TO TRADE", a, GREEN, 6.6, anchor="ms", tracking=1.4, key="b")
        g = ease_out(ramp(now, T("c06", 1.0), 1.0))
        if g > 0:
            v = E.value("med")
            txt = E["med"] if g >= 1 else f"{int(v * 100 * g)}¢"
            cv.text(L, 520, txt, "xb", 44.0, GREEN, fade_in(now, T("c06", 1.0), 0.2), tracking=-0.6)
            a, dy = rise(now, T("c06", 1.8))
            label(cv, L, 542 + dy, "AN OUNCE · THE USUAL TOLL ON GOLD", a, WHITE, 6.6, tracking=1.6, key="b")


@dataclass
class Relay:
    key: str = "relay"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [("A RELAY", T("c07", -0.1), WHITE), ("AROUND THE WORLD.", T("c07", 0.6), GREEN)])
        a0 = fade_in(now, T("c07", 0.8), 0.4)
        label(cv, R, 248, "THE TRACK IS A DRAWING · ILLUSTRATION", a0, GREY, 4.6, anchor="rs", tracking=1.2)
        label(cv, L, 262, "BAR = PRICES QUOTED IN EACH STAGE", a0, GREY, 5.0, tracking=1.2)
        yt = 520.0
        xs = [L + 50 + k * 125 for k in range(4)]
        cv.line([(L, yt), (R, yt)], GREY, 0.7 * a0, 0.8)
        cues = ["c08", "c09", "c10", "c11"]
        nmax = max(E.value(f"{c}_n") for _, c in SESSIONS)
        for k, ((name, cid), cue) in enumerate(zip(SESSIONS, cues, strict=True)):
            x = xs[k]
            on = T(cue, 0.0)
            g = ease_in_out(ramp(now, on + 0.4, 0.8))
            a, dy = rise(now, T("c07", 1.0 + 0.2 * k))
            cv.dot(x, yt, 5.0, GREEN if now >= on else WHITE, a)
            label(cv, x, yt + 20 + dy, name, a, WHITE, 6.4, anchor="ms", tracking=1.4, key="b")
            if g > 0:
                h = 200 * E.value(f"{cid}_n") / nmax * g
                cv.rect(x - 26, yt - 10 - h, x + 26, yt - 10, GREEN, 0.9)
                if g < 1:
                    spark(cv, x, yt - 10 - h, 1.0, now)
                cv.text(x, yt - 18 - h, E[f"{cid}_n"], "xb", 12.0, WHITE, fade_in(now, on + 1.1, 0.2), anchor="ms")
        # the baton runs the stages as the narrator names them, then loops
        t0, t1 = T("c08", 0.0), T("c11", 0.0)
        if now >= t0:
            if now < t1 + 0.6:
                u = np.interp(now, [T(c, 0.0) for c in cues], xs)
            else:
                u = xs[-1] + (R + 20 - xs[-1]) * ((now - t1 - 0.6) / 1.4 % 1.0)
            cv.dot(u, yt, 4.0, WHITE, 1.0)
            spark(cv, u, yt, 1.0, now, 1.1)
        a, dy = rise(now, T("c11", 2.0))
        tag(cv, L, 590 + dy, "THEN ASIA AGAIN · IT NEVER STOPS", GREEN, a, 7.0)


@dataclass
class Toll:
    key: str = "toll"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [("SAME TOLL,", T("c12", 1.0), WHITE), ("EVERY CITY.", T("c12", 1.6), GREEN)])
        a0 = fade_in(now, T("c12", 0.4), 0.4)
        label(cv, L, 262, "THE USUAL TOLL (MIDDLE PRICE GAP) · AN OUNCE", a0, GREY, 5.4, tracking=1.2)
        yb = 500.0
        xs = [L + 50 + k * 125 for k in range(4)]
        for k, (name, cid) in enumerate(SESSIONS):
            x = xs[k]
            g = ease_in_out(ramp(now, T("c12", 2.2 + 0.25 * k), 0.8))
            a, dy = rise(now, T("c12", 2.0 + 0.25 * k))
            label(cv, x, yb + 20 + dy, name, a, WHITE, 6.4, anchor="ms", tracking=1.4, key="b")
            cv.rect(x - 30, yb - 150, x + 30, yb, DARK_TRACK, a)
            h = 150 * E.value(f"{cid}_med") / 1.0 * g
            cv.rect(x - 30, yb - h, x + 30, yb, GREEN, 0.92 * a)
            cv.text(x, yb - h - 8, E[f"{cid}_med"], "xb", 14.0, WHITE, fade_in(now, T("c13", 0.3 + 0.2 * k), 0.2), anchor="ms")
        gl = ease_in_out(ramp(now, T("c13", 1.0), 1.0))
        if gl > 0:  # a level line runs across all four
            y = yb - 150 * E.value("med")
            cv.line([(L, y), (L + (R - L) * gl, y)], WHITE, 0.8, 0.8)
            spark(cv, L + (R - L) * gl, y, 1 - ramp(now, T("c13", 2.0), 0.5), now)


@dataclass
class Nervous:
    key: str = "nervous"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [("WHEN DEALERS", T("c14", -0.1), WHITE), ("GET NERVOUS.", T("c14", 0.5), RED)])
        # the gap stretches
        shake = fade_in(now, T("c14", 0.8), 0.4)
        stretch = ease_out(ramp(now, T("c15", 0.6), 1.0))
        full = R - L
        a0 = fade_in(now, T("c14", 0.6), 0.3)
        scale = full / 3.0  # dollars an ounce -> px
        w_med, w_hi = E.value("med") * scale, E.value("p95") * scale
        w = w_med + (w_hi - w_med) * stretch
        cv.rect(L, 270, L + full, 290, DARK_TRACK, a0)
        cv.rect(L, 270, L + w, 290, RED if stretch > 0.3 else GREEN, 0.92 * a0)
        if 0 < stretch < 1:
            spark(cv, L + w, 280, 1.0, now, 1.3)
        dx = shake * (1 - stretch) * 1.5 * np.sin(29 * now)
        label(cv, L + dx, 262, "THE TOLL", a0, WHITE, 6.0, tracking=1.4, key="b")
        cv.text(L + w + 6, 288, E["p95"] if stretch >= 1 else E["med"], "xb", 16.0, WHITE, a0)
        # the priciest tenth of prices, by city
        a1 = fade_in(now, T("c16", 0.0), 0.4)
        label(cv, L, 336, "WHERE THE PRICIEST TENTH OF TOLLS STARTS · AN OUNCE", a1, GREY, 5.0, tracking=1.2)
        for k, (name, cid, col) in enumerate((("NEW YORK", "ny_p90", RED), ("LONDON", "london_p90", GREEN))):
            y = 360 + 30 * k
            g = ease_in_out(ramp(now, T("c16", 0.3 + 0.5 * k), 0.7))
            label(cv, L, y + 10, name, a1, WHITE, 6.4, tracking=1.4, key="b")
            cv.rect(L + 90, y, R - 50, y + 14, DARK_TRACK, a1)
            cv.rect(L + 90, y, L + 90 + (R - 140 - L) * E.value(cid) / 3.0 * g, y + 14, col, 0.92 * a1)
            cv.text(R, y + 12, E[cid], "xb", 13.0, WHITE, fade_in(now, T("c16", 0.9 + 0.5 * k), 0.2), anchor="rs")
        # by month: one month holds nearly all of it
        a2 = fade_in(now, T("c17", 0.0), 0.4)
        label(cv, L, 448, "THE SAME, MONTH BY MONTH", a2, GREY, 5.0, tracking=1.2)
        for k, (name, cid) in enumerate((("MAY", "may_p90"), ("JUNE", "jun_p90"), ("JULY", "jul_p90"), ("AUGUST", "aug_p90"))):
            x = L + 50 + k * 125
            g = ease_in_out(ramp(now, T("c17", 0.3 + 0.2 * k), 0.7))
            v = E.value(cid)
            col = RED if v > 1 else GREEN
            h = 110 * v / 3.0 * g
            cv.rect(x - 26, 600 - h, x + 26, 600, col, 0.92 * a2)
            label(cv, x, 614, name, a2, WHITE, 6.0, anchor="ms", tracking=1.2, key="b")
            cv.text(x, 600 - h - 6, E[cid], "xb", 12.0, WHITE, fade_in(now, T("c17", 1.0 + 0.2 * k), 0.2), anchor="ms")


@dataclass
class Lesson:
    key: str = "lesson"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        # the gap, one more time: the two tags drift apart (the punch headline says it)
        g = ease_in_out(ramp(now, T("c18", 0.2), 1.2))
        for side, word in ((-1, "THE PRICE YOU SEE"), (1, "THE PRICE YOU GET")):
            x = 288 + side * (8 + 30 * g) - (170 if side < 0 else 0)
            price_tag(cv, x, 300, 170, word, WHITE if side < 0 else AMBER, fade_in(now, T("c18", 0.0), 0.3), 0.0, now)
        a0 = fade_in(now, T("c19", 0.0), 0.5)
        if a0 > 0:
            label(cv, R, 380, "PEOPLE QUOTING PRICES · ILLUSTRATION", a0, GREY, 4.6, anchor="rs", tracking=1.2)
            rng = np.random.default_rng(9)
            pts = rng.uniform([L, 395], [R, 540], size=(60, 2))
            for i, (x, y) in enumerate(pts):
                tw = 0.5 + 0.5 * np.sin(2.6 * now + i * 1.7)
                g = fade_in(now, T("c19", 0.02 * i), 0.3)
                cv.rect(x, y, x + 14, y + 7, WHITE if i % 5 else GREEN, a0 * g * (0.3 + 0.7 * tw))
        a, dy = rise(now, T("c20", 0.3))
        tag(cv, L, 590 + dy, "CHECK THE TOLL FIRST", GREEN, a, 10.0)


@dataclass
class EndCard:
    key: str = "end"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t0 = T("c21", -0.55)
        background_chart(cv, now, t0 - 11.0, t0 + 6.0, 0.16)
        a, dy = rise(now, t0 + 0.15)
        g = ease_out(ramp(now, t0 + 0.1, 0.6))
        cv.rect(L, 318, L + 2.0, 318 + 62 * g, GREEN, a)
        label(cv, L + 14, 346 + dy, "AURUM", a, WHITE, 22.0, tracking=8.0, key="xb")
        label(cv, L + 15, 366 + dy, "QUANTITATIVE RESEARCH", a, GREY, 7.4, tracking=3.2)
        a2, dy2 = rise(now, t0 + 0.9)
        label(cv, L + 15, 428 + dy2, "RESEARCH  ·  AURUM M90 · REAL GOLD QUOTES", a2, WHITE, 8.6, tracking=2.8, key="b")
        label(cv, L + 15, 444 + dy2, "WATCH THE TOLL", a2, GREEN, 7.4, tracking=2.4, key="b")
        label(cv, L + 15, 458 + dy2, "NOT TRADING OR FINANCIAL ADVICE", a2, GREY, 7.4, tracking=2.4)


__all__ = ["EndCard", "Hook", "Lesson", "Nervous", "Relay", "Shop", "Toll"]
