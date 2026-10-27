"""Episode 04's scenes: the question, the spread, the stops, the glitch, the toll.

Every keyframe is written against the narration line it illustrates
(`T("c08", 0.3)` = 0.3 s into line c08). Positions are in the series'
576x1024 design space; components, sizes, colours and easing are episode
01's (gsv), the layouts follow episodes 02 and 03. Every figure is a claim
from project/evidence.json; the two drawings that are not data (the quote
ladder and the order of the exit dots) say so on screen.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from gsv import chart as ch
from gsv.core import (
    GREEN,
    GREY,
    LEVEL,
    RED,
    WHITE,
    Canvas,
    ease_in_out,
    ease_out,
    fade_in,
    ramp,
)
from gsv.scenes import L, R, label, rise
from gsv.scenes2 import BAR_FILL, DARK_TRACK, background_chart, fit

from .data import E

HEAD_SIZE = 21.15  # episode 01's headline size


def headline(cv: Canvas, now: float, lines: list[tuple[str, float, str]], out: float = 1.0, y: float = 177.0, size: float = HEAD_SIZE) -> None:
    """Episode 01's two-tone headline: each line rises in."""
    for text, t0, col in lines:
        a, dy = rise(now, t0)
        cv.text(L, y + dy, text, "xb", size, col, a * out)
        y += size * 1.16


def meta(cv: Canvas, now: float, t0: float, text: str, out: float = 1.0) -> None:
    a, dy = rise(now, t0)
    label(cv, R, 173 + dy, text, a * out, GREY, 5.0, anchor="rs", tracking=1.6)


def out_of(now: float, t0: float, dur: float = 0.45) -> float:
    return 1 - ease_in_out(ramp(now, t0, dur))


def chip(cv: Canvas, x: float, y: float, word: str, col: str, a: float, size: float = 5.2, anchor: str = "rs") -> None:
    w = cv.measure(word, "b", size, 0.6) + 7
    x0 = x - w if anchor == "rs" else x
    cv.rect(x0, y - 7.5, x0 + w, y + 3, col, 0.16 * a)
    label(cv, x0 + 3.5, y, word, a, col, size, tracking=0.6, key="b")


def pair(cv: Canvas, now: float, left: str, right: str, t0: float, y: float, col: str, size: float) -> None:
    """Episode 02's verdict grammar: a question, then its answer on the right."""
    a, dy = rise(now, t0)
    cv.text(L, y + dy, left, "xb", size, GREY, a)
    a, dy = rise(now, t0 + 0.6)
    cv.text(R, y + dy, right, "xb", size, col, a, anchor="rs")


def unequal(cv: Canvas, now: float, top: str, bottom: str, t0: float, y: float) -> None:
    """Episode 01's closing grammar: A / ≠ / B."""
    tsize = fit(cv, "HIGH RECLAIM RATE", "b", 248, 3.2)
    a, dy = rise(now, t0)
    label(cv, L, y + dy, top, a, WHITE, tsize, tracking=3.2, key="b")
    a, dy = rise(now, t0 + 0.35)
    cv.text(L + 1, y + 44 + dy, "≠", "xb", 24.0, GREEN, a)
    a, dy = rise(now, t0 + 0.7)
    label(cv, L, y + 72 + dy, bottom, a, WHITE, tsize, tracking=3.2, key="b")


# =========================================================================================
# 1. The question
# =========================================================================================

CLAIMS = ["THEY HUNT YOUR STOPS", "THEY FAKE CRASHES", "THEY CHARGE MORE WHEN THEY CAN"]


@dataclass
class Hook:
    key: str = "hook"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        background_chart(cv, now, -4.0, 14.0, 0.22)
        big = fit(cv, "IS THE MARKET", "xb", 470)
        for text, t0, col, y in (("IS THE MARKET", 0.2, WHITE, 268.0), ("A SCAM?", T("c01", 1.1), RED, 268.0 + big * 1.12)):
            a, dy = rise(now, t0)
            cv.text(L, y + dy, text, "xb", big, col, a)
        meta(cv, now, 0.5, "AURUM RESEARCH")
        for k, text in enumerate(CLAIMS):
            t0 = T("c02", 0.1 + 0.35 * k)
            a, dy = rise(now, t0)
            if a <= 0:
                continue
            y = 380 + 34 * k
            cv.rect(L, y - 15 + dy, R, y + 9 + dy, "#11151A", 0.92 * a)
            cv.frame_rect(L, y - 15 + dy, R, y + 9 + dy, GREY, 0.45 * a, w=0.6)
            label(cv, L + 9, y + 1 + dy, text, a, WHITE, 6.6, tracking=2.0, key="b")
            chip(cv, R - 8, y + 1 + dy, "CLAIM", RED, a)
        # the data we checked it against
        if now >= T("c03", 1.4):
            g = ease_out(ramp(now, T("c03", 1.4), 1.6))
            n = E.value("ticks")
            txt = E["ticks"] if g >= 1 else f"{int(n * g):,}"
            a = fade_in(now, T("c03", 1.4), 0.2)
            cv.text(L, 540, txt, "xb", 40.0, WHITE, a, tracking=-0.6)
            a2, dy = rise(now, T("c03", 2.0))
            label(cv, L, 558 + dy, f"REAL GOLD QUOTES · {E['span']} · ONE BY ONE", a2, GREY, 6.0, tracking=1.8, key="b")


# =========================================================================================
# 2. What a market maker is: two prices, and the gap between them
# =========================================================================================


@dataclass
class Maker:
    key: str = "maker"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t_in = T.scene_in("maker")
        headline(cv, now, [("TWO PRICES.", T("c04", 0.0), WHITE), ("ONE GAP.", T("c05", 0.0), GREY)])
        meta(cv, now, t_in + 0.4, "WHAT A MARKET MAKER DOES")
        x0, x1, mid, gap = L, R, 430.0, 70.0
        u = now - t_in
        drift = 9 * np.sin(0.9 * u) + 4 * np.sin(2.3 * u + 1.0)  # quotes move; the gap does not
        ga = ease_out(ramp(now, T("c04", 0.9), 0.6))
        gb = ease_out(ramp(now, T("c04", 2.4), 0.6))
        y_ask, y_bid = mid - gap / 2 + drift, mid + gap / 2 + drift
        if gb > 0:
            cv.line([(x0, y_ask), (x0 + (x1 - x0) * gb, y_ask)], LEVEL, 0.9, 1.4)
            a, dy = rise(now, T("c04", 2.5))
            label(cv, x1, y_ask - 8 + dy, "YOU BUY FROM THEM HERE", a, WHITE, 6.4, anchor="rs", tracking=1.8, key="b")
        if ga > 0:
            cv.line([(x0, y_bid), (x0 + (x1 - x0) * ga, y_bid)], LEVEL, 0.9, 1.4)
            a, dy = rise(now, T("c04", 1.0))
            label(cv, x0, y_bid + 16 + dy, "YOU SELL TO THEM HERE", a, WHITE, 6.4, tracking=1.8, key="b")
        if now >= T("c05", 0.2):
            g = ease_out(ramp(now, T("c05", 0.2), 0.5))
            xb = (x0 + x1) / 2
            cv.rect(x0, y_ask, x0 + (x1 - x0) * g, y_bid, GREEN, 0.10)
            for yy in (y_ask, y_bid):
                cv.line([(xb - 5, yy), (xb + 5, yy)], GREEN, g, 1.0)
            cv.line([(xb, y_ask), (xb, y_ask + (y_bid - y_ask) * g)], GREEN, g, 1.0)
            a, dy = rise(now, T("c05", 0.4))
            label(cv, xb + 10, (y_ask + y_bid) / 2 + 3 + dy, "THE SPREAD = THEIR FEE", a, GREEN, 7.0, tracking=1.8, key="b")
        a, dy = rise(now, T("c05", 1.8))
        label(cv, L, 560 + dy, f"ON GOLD, TYPICALLY {E['med']} AN OUNCE", a, WHITE, 8.0, tracking=2.0, key="b")
        label(cv, L, 600, "ILLUSTRATION · THE TYPICAL GAP IS MEASURED", fade_in(now, t_in + 0.3, 0.4), GREY, 4.6, tracking=1.4)


# =========================================================================================
# 3. Claim one: stops. 347 real exits, second by second
# =========================================================================================

COLS = 21


@dataclass
class Stops:
    key: str = "stops"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        a, dy = rise(now, T("c06", -0.2))
        chip(cv, L, 150 + dy, "CLAIM ONE", RED, a, 5.6, anchor="ls")
        headline(cv, now, [("DO THEY HUNT", T("c06", 0.0), WHITE), ("YOUR STOPS?", T("c06", 0.3), GREY)])
        for k, (text, off) in enumerate((("THE CLAIM: YOUR SAFETY EXIT", 1.2), ("FILLS AT A WORSE PRICE", 2.3))):
            a, dy = rise(now, T("c06", off))
            label(cv, L, 226 + 13 * k + dy, text, a * out_of(now, T("c07", 0.0), 0.4), RED, 6.4, tracking=1.8, key="b")
        n = E.value("exits")
        share = E.value("at_price")
        num, den = (int(x) for x in E["at_price"].split(" in "))
        x0, y0, step = L + 6, 262.0, 20.0
        t_fill = T("c07", 0.2)
        k_shown = int(n * ease_in_out(ramp(now, t_fill, 2.2)))
        t_col = T("c08", 0.1)
        c_g = ease_in_out(ramp(now, t_col, 1.2))
        for i in range(k_shown):
            r, c = divmod(i, COLS)
            x, y = x0 + c * step * 1.22, y0 + r * step * 0.8
            green = (i % den) < num and i / n <= c_g
            # a slow shimmer keeps the held grid alive under the narration (motion design, not data)
            glow = 0.82 + 0.18 * np.sin(2.4 * (now - t_col) - 0.35 * c) if green else 0.75
            cv.dot(x, y, 3.5, GREEN if green else BAR_FILL, glow)
        a, dy = rise(now, T("c07", 0.6))
        label(cv, R, 248 + dy, f"{E['exits']} REAL EXITS · ONE DOT EACH", a, GREY, 5.2, anchor="rs", tracking=1.4)
        yl = y0 + (n // COLS + 1) * step * 0.8 + 6
        a, dy = rise(now, T("c08", 0.6))
        label(cv, L, yl + dy, f"{E['at_price'].upper()} · FILLED EXACTLY AT THE STOP", a, GREEN, 7.0, tracking=1.8, key="b")
        label(cv, L, yl + 12 + dy, "THE REST: PRICE JUMPED PAST THE LEVEL", a, GREY, 5.0, tracking=1.4)
        for k, (what, val, col, off) in enumerate((
            ("TYPICAL EXTRA COST", E["gap_median"], WHITE, 1.5),
            (f"AVERAGE, ON A {E['stake_usd']} TRADE", E["cost_usd"], WHITE, 3.8),
        )):
            a, dy = rise(now, T("c09", off))
            y = yl + 34 + 24 * k
            label(cv, L, y + dy, what, a, GREY, 6.0, tracking=1.8, key="b")
            cv.text(R, y + 3 + dy, val, "xb", 16.0, col, a, anchor="rs")
        _ = share


# =========================================================================================
# 4. The glitch: a crash that never happened
# =========================================================================================


@dataclass
class Glitch:
    key: str = "glitch"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t_in = T.scene_in("glitch")
        headline(cv, now, [("A CRASH", T("c10", -0.1), WHITE), ("IN ONE SECOND?", T("c10", 0.3), GREY)])
        x0, x1, y0, y1 = L + 64, R - 10, 262.0, 452.0
        lo, hi = 4500.0, 4900.0

        def Y(v: float) -> float:  # noqa: N802
            return y1 - (v - lo) / (hi - lo) * (y1 - y0)

        a0 = fade_in(now, t_in + 0.3, 0.4)
        for cid in ("bad_high", "bad_low", "bad_open"):
            label(cv, x0 - 6, Y(E.value(cid)) + 2, E[cid], a0 if cid != "bad_open" else fade_in(now, T("c10", 1.0), 0.3), GREY, 4.8, anchor="rs", tracking=0.8)
        # that day's real range, every five minutes
        g = ease_out(ramp(now, t_in + 0.4, 0.6))
        cv.rect(x0, Y(E.value("bad_high")), x0 + (x1 - x0) * g, Y(E.value("bad_low")), GREEN, 0.14 * a0)
        a, dy = rise(now, t_in + 0.6)
        label(cv, x1, Y(E.value("bad_high")) - 7 + dy, "THAT DAY'S REAL PRICES", a, GREEN, 5.4, anchor="rs", tracking=1.4, key="b")
        # the print: from the previous close, straight down
        xs = x0 + (x1 - x0) * 0.62
        if now >= T("c10", 0.9):
            gd = ease_in_out(ramp(now, T("c10", 0.9), 0.35))
            ys = Y(E.value("bad_prev")) + (Y(E.value("bad_open")) - Y(E.value("bad_prev"))) * gd
            cv.line([(xs, Y(E.value("bad_prev"))), (xs, ys)], RED, 0.9, 1.6)
            cv.dot(xs, ys, 3.6, RED, 1.0)
            if gd >= 1:
                ch.ring(cv, xs, ys, now, T("c10", 1.3), RED, 1.0, r=6.0)
                a, dy = rise(now, T("c10", 1.4))
                label(cv, xs + 12, ys + 3 + dy, f"DOWN {E['bad_drop']} IN ONE SECOND?", a, RED, 6.4, tracking=1.6, key="b")
        if now >= T("c10", 2.4):  # where it was a second before
            g = ease_out(ramp(now, T("c10", 2.4), 0.6))
            yp = Y(E.value("bad_prev"))
            cv.line([(x0, yp), (x0 + (xs - x0) * g, yp)], WHITE, 0.6, 0.8)
            a, dy = rise(now, T("c10", 2.6))
            label(cv, x0 + 4, yp - 5 + dy, f"ONE SECOND EARLIER: {E['bad_prev']}", a, WHITE, 5.0, tracking=1.2, key="b")
        if now >= T("c11", 0.2):
            a, dy = rise(now, T("c11", 0.2))
            ys = Y(E.value("bad_open"))
            chip(cv, xs + 12, ys + 20 + dy, "NEVER TRADED HERE", WHITE, a, 6.0, anchor="ls")
            a, dy = rise(now, T("c11", 1.6))
            label(cv, xs + 12, ys + 38 + dy, "A BAD PRICE IN THE DATA FEED", a, GREY, 5.4, tracking=1.4, key="b")
        if now >= T("c12", 0.0):
            unequal(cv, now, "LOOKED LIKE A CRIME", "WAS A GLITCH", T("c12", 0.0), 520.0)


# =========================================================================================
# 5. Claim two: they charge more when they can (partly true)
# =========================================================================================

MONTHS = [("MAY", "may"), ("JUN", "jun"), ("JUL", "jul"), ("AUG", "aug")]
SESSIONS = [("ASIA", "asia"), ("LONDON", "london"), ("NEW YORK", "ny")]


@dataclass
class Spread:
    key: str = "spread"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        a, dy = rise(now, T("c13", -0.2))
        chip(cv, L, 150 + dy, "CLAIM TWO", RED, a, 5.6, anchor="ls")
        headline(cv, now, [("DO THEY CHARGE", T("c13", 0.0), WHITE), ("MORE WHEN THEY CAN?", T("c13", 0.3), GREY)])
        vmax = 3.0
        x0, base, top = L, 470.0, 280.0

        def H(v: float) -> float:  # noqa: N802
            return (base - top) * v / vmax

        a0 = fade_in(now, T("c14", -0.2), 0.4)
        label(cv, L, 262, "THE GAP ON GOLD, DOLLARS AN OUNCE · BY MONTH", a0, GREY, 5.0, tracking=1.4)
        cv.line([(x0, base), (R, base)], GREY, 0.5 * a0, 0.6)
        w = (R - x0) / len(MONTHS)
        for k, (name, cid) in enumerate(MONTHS):
            xc = x0 + w * (k + 0.5)
            label(cv, xc, base + 13, name, a0, GREY, 5.4, anchor="ms", tracking=1.6, key="b")
            # typical gap: a dot near the floor
            gm = fade_in(now, T("c14", 0.4 + 0.15 * k), 0.3)
            cv.dot(xc, base - H(E.value(f"{cid}_med")), 3.0, WHITE, gm)
            # the costly tenth: bars
            t0 = T("c15", 0.3 + (0.5 if cid == "jun" else 0.0))
            gb = ease_in_out(ramp(now, t0, 1.0 if cid == "jun" else 0.6))
            if gb > 0:
                h = H(E.value(f"{cid}_p90")) * gb
                cv.rect(xc - 30, base - h, xc + 30, base, RED if cid == "jun" else BAR_FILL, 0.85)
                if gb >= 1:
                    a, dy = rise(now, t0 + (1.0 if cid == "jun" else 0.6))
                    cv.text(xc, base - h - 6 + dy, E[f"{cid}_p90"], "xb", 10.0, WHITE, a, anchor="ms")
        a, dy = rise(now, T("c14", 1.6))
        label(cv, R, 282 + dy, f"DOTS: THE TYPICAL GAP, ABOUT {E['med']}", a * out_of(now, T("c15", 0.0), 0.3), WHITE, 5.4, anchor="rs", tracking=1.4, key="b")
        a, dy = rise(now, T("c15", 0.3))
        label(cv, R, 282 + dy, "BARS: THE COSTLIEST TENTH OF QUOTES", a, RED, 5.4, anchor="rs", tracking=1.4, key="b")
        # by session
        ys = 520.0
        a1 = fade_in(now, T("c16", 0.0), 0.3)
        label(cv, L, ys, "THE COSTLIEST TENTH, BY TRADING HOURS", a1, GREY, 5.0, tracking=1.4)
        for k, (name, cid) in enumerate(SESSIONS):
            y = ys + 18 + 22 * k
            t0 = T("c16", 0.2 + 0.3 * k)
            a, dy = rise(now, t0)
            if a <= 0:
                continue
            label(cv, L, y + 4 + dy, name, a, WHITE if cid == "ny" else GREY, 6.0, tracking=1.8, key="b")
            g = ease_out(ramp(now, t0, 0.6))
            x_a = L + 110
            cv.rect(x_a, y - 3, R - 70, y + 5, DARK_TRACK, a)
            cv.rect(x_a, y - 3, x_a + (R - 70 - x_a) * E.value(f"{cid}_p90") / vmax * g, y + 5, RED if cid == "ny" else BAR_FILL, 0.85 * a)
            cv.text(R, y + 6 + dy, E[f"{cid}_p90"], "xb", 9.0, WHITE, a, anchor="rs")


# =========================================================================================
# 6. A toll, not a trap
# =========================================================================================


@dataclass
class Toll:
    key: str = "toll"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t_in = T.scene_in("toll")
        background_chart(cv, now, t_in - 4.0, t_in + 12.0, 0.16)
        headline(cv, now, [("IT COSTS MORE AT TIMES.", T("c17", 0.0), WHITE), ("IN PLAIN SIGHT.", T("c17", 2.2), GREY)])
        unequal(cv, now, "A TOLL", "A TRAP", T("c18", -0.1), 300.0)
        a, dy = rise(now, T("c19", 0.0))
        label(cv, L, 452 + dy, "THE REAL SURPRISE", a, GREY, 5.4, tracking=2.0)
        vmax = E.value("med") * 1.15
        for k, (name, cid, col, off) in enumerate((
            ("WE ASSUMED", "assumed", BAR_FILL, 0.6),
            ("WE MEASURED", "med", GREEN, 2.6),
        )):
            y = 482 + 40 * k
            a, dy = rise(now, T("c19", off))
            if a <= 0:
                continue
            label(cv, L, y - 7 + dy, name, a, WHITE, 6.4, tracking=2.0, key="b")
            g = ease_in_out(ramp(now, T("c19", off), 0.8))
            cv.rect(L, y, R - 80, y + 10, DARK_TRACK, a)
            cv.rect(L, y, L + (R - 80 - L) * E.value(cid) / vmax * g, y + 10, col, 0.9 * a)
            cv.text(R, y + 11 + dy, E[cid], "xb", 14.0, WHITE, a, anchor="rs")
        a, dy = rise(now, T("c19", 3.6))
        label(cv, L, 580 + dy, f"{E['ratio']} WHAT WE HAD BUDGETED", a, GREEN, 7.4, tracking=2.0, key="b")


# =========================================================================================
# 7. Verdict, then the end card
# =========================================================================================


@dataclass
class Verdict:
    key: str = "verdict"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t_in = T.scene_in("verdict")
        background_chart(cv, now, t_in - 4.0, t_in + 12.0, 0.20)
        a, dy = rise(now, t_in + 0.6)
        label(cv, L, 160 + dy, f"AURUM M90 · P833 · {E['ticks_m'].upper()} GOLD QUOTES", a, GREY, 5.4, tracking=2.0)
        q = fit(cv, "EXPENSIVE?", "xb", 230)
        pair(cv, now, "RIGGED?", "NO SIGN.", T("c20", 0.0), 230.0, GREEN, q)
        pair(cv, now, "EXPENSIVE?", "YES.", T("c21", 0.0), 272.0, RED, q)
        a, dy = rise(now, T("c21", 1.4))
        cv.line([(L, 300), (R, 300)], GREY, 0.18 * a, 0.5)
        for k, (what, state, col) in enumerate((
            ("STOPS FILLED AT YOUR PRICE", E["at_price"].upper(), GREEN),
            ("THE ONE-SECOND CRASH", "A DATA ERROR", GREEN),
            ("THE COSTLY QUOTES", "REAL, AND VISIBLE", RED),
        )):
            a, dy = rise(now, T("c21", 1.6 + 0.4 * k))
            y = 332 + 28 * k
            label(cv, L, y + dy, what, a, WHITE, 6.2, tracking=2.0, key="b")
            label(cv, R, y + dy, state, a, col, 6.2, anchor="rs", tracking=2.0, key="b")
        unequal(cv, now, "COSTS", "CHEATS", T("c21", 2.0), 440.0)


@dataclass
class EndCard:
    key: str = "end"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t0 = T("c22", -0.55)
        background_chart(cv, now, t0 - 11.0, t0 + 6.0, 0.16)
        a, dy = rise(now, t0 + 0.15)
        g = ease_out(ramp(now, t0 + 0.1, 0.6))
        cv.rect(L, 318, L + 2.0, 318 + 62 * g, GREEN, a)
        label(cv, L + 14, 346 + dy, "AURUM", a, WHITE, 22.0, tracking=8.0, key="xb")
        label(cv, L + 15, 366 + dy, "QUANTITATIVE RESEARCH", a, GREY, 7.4, tracking=3.2)
        a2, dy2 = rise(now, t0 + 0.9)
        label(cv, L + 15, 428 + dy2, "RESEARCH  ·  AURUM M90 · P833", a2, WHITE, 8.6, tracking=2.8, key="b")
        label(cv, L + 15, 444 + dy2, "STATUS: NO SIGN OF RIGGING IN OUR DATA", a2, GREY, 7.4, tracking=2.4)
        label(cv, L + 15, 458 + dy2, f"GOLD QUOTES {E['span']} · ONE STRATEGY'S EXITS", a2, GREY, 7.4, tracking=2.4)
        label(cv, L + 15, 472 + dy2, "NOT TRADING ADVICE", a2, GREY, 7.4, tracking=2.4)


__all__ = ["EndCard", "Glitch", "Hook", "Maker", "Spread", "Stops", "Toll", "Verdict"]
