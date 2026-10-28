"""Episode 08's scenes: the failed idea, its two clues, and the fix.

Every keyframe is written against the narration line it illustrates. Every
figure is a claim from project/evidence.json (BARAR-ZENIN's findings page at
a pinned commit). The interest flow, the six arrows, the stacking bars and
the pair grid are drawings of an idea, not data, and say so on screen.
Components and easing are episode 01's (gsv), the motion is the upgrade's
(gsv/fx).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from gsv.core import GREEN, GREY, RED, WHITE, Canvas, ease_in_out, ease_out, fade_in, ramp
from gsv.fx import kinetic, spark
from gsv.scenes import L, R, label, rise
from gsv.scenes2 import BAR_FILL, DARK_TRACK, background_chart, fit

from .data import E

HEAD_SIZE = 26.0


def headline(cv: Canvas, now: float, lines: list[tuple[str, float, str]], y: float = 177.0, size: float = HEAD_SIZE) -> None:
    for text, t0, col in lines:
        kinetic(cv, now, L, y, text, t0, size, col, GREEN if col != GREEN else WHITE)
        y += size * 1.16


def meta(cv: Canvas, now: float, t0: float, text: str, y: float = 173.0) -> None:
    a, dy = rise(now, t0)
    label(cv, R, y + dy, text, a, GREY, 5.0, anchor="rs", tracking=1.6)


def tag(cv: Canvas, x: float, y: float, word: str, col: str, a: float, size: float = 6.4) -> None:
    """Episode 05's chip: a solid bar and white text."""
    cv.rect(x, y - size * 1.3, x + 3, y + size * 0.45, col, a)
    label(cv, x + 8, y, word, a, WHITE, size, tracking=1.2, key="b")


def illustration(cv: Canvas, a: float, y: float = 248.0) -> None:
    label(cv, R, y, "A DRAWING OF THE IDEA · ILLUSTRATION", a, GREY, 4.6, anchor="rs", tracking=1.2)


# =========================================================================================


@dataclass
class Hook:
    key: str = "hook"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        background_chart(cv, now, -4.0, 10.0, 0.22)
        big = fit(cv, "OUR BEST IDEA", "xb", 490)
        kinetic(cv, now, L, 270, "OUR BEST IDEA", 0.15, big, WHITE, RED, per_word=0.16)
        kinetic(cv, now, L, 270 + big * 1.15, "FAILED.", T("c01", 0.8), big, RED, WHITE, per_word=0.2)
        kinetic(cv, now, L, 270 + big * 2.6, "GOOD NEWS?", T("c02", 0.3), big, GREEN, WHITE, per_word=0.2)
        g = ease_out(ramp(now, T("c02", 0.3), 0.7))
        if g > 0:  # a strike sweeps through FAILED
            w = cv.measure("FAILED.", "xb", big)
            y = 270 + big * 1.15 - big * 0.32
            cv.rect(L, y, L + w * g, y + 3, GREEN, 0.95)
            spark(cv, L + w * g, y + 1.5, 1 - ramp(now, T("c02", 1.0), 0.4), now, 1.2)
        a, dy = rise(now, T("c02", 1.2))
        label(cv, L, 470 + dy, "BARAR-ZENIN RESEARCH · WHY IT FAILED, AND WHAT COMES NEXT", a, GREY, 6.0, tracking=1.6, key="b")


@dataclass
class Idea:
    key: str = "idea"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [("THE IDEA:", T("c03", -0.1), GREY), ("CARRY.", T("c03", 0.4), WHITE)])
        illustration(cv, fade_in(now, T("c04", 0.0), 0.4) * (1 - fade_in(now, T("c05", 0.6), 0.3)))
        # two currencies; the interest difference flows to the one you hold
        a = 1 - fade_in(now, T("c05", 0.6), 0.4)
        if a > 0:
            xh, xl, yc = L + 70, R - 70, 330.0
            for x, name, col, t0 in ((xh, "HIGH INTEREST", GREEN, 0.2), (xl, "LOW INTEREST", GREY, 0.6)):
                g, dy = rise(now, T("c04", t0))
                r = 30 + 2 * np.sin(2 * now + x)
                cv.ring(x, yc + dy, r, col, g * a, 1.4)
                cv.dot(x, yc + dy, 8, col, g * a)
                label(cv, x, yc + 52 + dy, name, g * a, col, 6.0, anchor="ms", tracking=1.4, key="b")
            gf = fade_in(now, T("c04", 1.4), 0.4) * a
            for k in range(7):  # the difference, flowing
                u = ((now - T("c04", 1.4)) * 0.45 + k / 7) % 1.0
                x = xl - 34 - (xl - xh - 68) * u
                cv.dot(x, yc - 8 * np.sin(np.pi * u), 3.0, GREEN, gf * np.sin(np.pi * u))
            g, dy = rise(now, T("c04", 2.2))
            label(cv, (xh + xl) / 2, yc - 44 + dy, "YOU HOLD THIS ONE · YOU COLLECT THE GAP", g * a, WHITE, 5.6, anchor="ms", tracking=1.2, key="b")
        # the test, and the scores
        a, dy = rise(now, T("c05", 0.4))
        tag(cv, L, 262 + dy, f"REAL PRICES {E['fx_years']} · COSTS CHARGED", GREY, a, 7.0)
        a0 = fade_in(now, T("c06", -0.2), 0.4)
        if a0 > 0:
            x0, x1 = L + 110, R
            label(cv, x1, 300, "SCORE (RETURN FOR THE BUMPS) · HIGHER IS BETTER", a0, GREY, 4.8, anchor="rs", tracking=1.2)
            cv.line([(x1, 306), (x1, 470)], GREY, 0.6 * a0, 0.6)
            rows = (("JUST HOLDING", "f_bh_hi", WHITE, T("c06", 0.3)),
                    ("CARRY", "f_carry_hi", RED, T("c06", 2.6)),
                    ("RANDOM GUESSER", "f_null_hi", BAR_FILL, T("c07", 0.6)))
            for k, (name, cid, col, t0) in enumerate(rows):
                y = 330 + 46 * k
                g = ease_in_out(ramp(now, t0, 0.8))
                a1, dy = rise(now, t0 - 0.2)
                label(cv, L, y + 6 + dy, name, a1, WHITE, 6.6, tracking=1.4, key="b")
                cv.rect(x0, y - 6, x1, y + 10, DARK_TRACK, a1)
                w = (x1 - x0) * abs(E.value(cid)) / 0.5 * g
                cv.rect(x1 - w, y - 6, x1, y + 10, col, 0.92 * a1)
                if 0 < g < 1:
                    spark(cv, x1 - w, y + 2, 1.0, now)
                cv.text(x1 - w - 6, y + 6, E[cid], "xb", 9.0, WHITE, fade_in(now, t0 + 0.7, 0.2), anchor="rs")
            a, dy = rise(now, T("c07", 1.8))
            tag(cv, L, 500 + dy, f"CARRY BEAT RANDOM BY JUST {E['carry_edge']}", RED, a, 7.0)


@dataclass
class ClueOne:
    key: str = "clue1"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [("CLUE ONE:", T("c08", 1.2), GREEN), ("ALL AGAINST", T("c09", 0.2), WHITE), ("THE DOLLAR.", T("c09", 0.8), WHITE)])
        illustration(cv, fade_in(now, T("c09", 0.6), 0.4), 270)
        n = E.value("n_pairs")
        cx, cy, rr = 288.0, 420.0, 110.0
        a0 = fade_in(now, T("c09", 0.6), 0.4)
        cv.ring(cx, cy, 26 + 2 * np.sin(3 * now), WHITE, a0, 1.4)
        label(cv, cx, cy + 3, "USD", a0, WHITE, 9.0, anchor="ms", tracking=1.2, key="xb")
        turn = ease_in_out(ramp(now, T("c10", 0.6), 1.4))
        for k in range(n):
            ang = -np.pi / 2 + 2 * np.pi * k / n
            x, y = cx + rr * np.cos(ang), cy + rr * np.sin(ang)
            g, _ = rise(now, T("c09", 1.0 + 0.15 * k))
            cv.line([(cx + 28 * np.cos(ang), cy + 28 * np.sin(ang)), (x - 10 * np.cos(ang), y - 10 * np.sin(ang))], GREY, 0.6 * g, 0.6)
            cv.dot(x, y, 9, GREEN if turn > 0.5 else WHITE, g)
            # each pair's bet: spread out at first, then all the same way
            d = ang + (0.0 - ang) * turn
            col = RED if turn > 0.5 else GREEN
            cv.line([(x, y), (x + 22 * np.cos(d), y + 22 * np.sin(d))], col, g, 1.4)
            cv.dot(x + 22 * np.cos(d), y + 22 * np.sin(d), 2.2, col, g)
            if 0 < turn < 1:
                spark(cv, x + 22 * np.cos(d), y + 22 * np.sin(d), 0.8, now, 0.7)
        a, dy = rise(now, T("c10", 2.0))
        tag(cv, L, 590 + dy, f"ONE BET, NOT {E['n_pairs']}", RED, a, 9.0)


@dataclass
class ClueTwo:
    key: str = "clue2"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [("CLUE TWO:", T("c11", -0.1), GREEN), ("TOO FEW PAIRS.", T("c11", 0.5), WHITE)])
        # ours vs a real carry fund
        n, m = E.value("n_pairs"), E.value("real_books")
        for row, (name, count, col, t0) in enumerate(((f"OURS: {E['n_pairs']}", n, RED, T("c11", 0.6)),
                                                       (f"REAL FUNDS: {E['real_books']}", m, GREEN, T("c11", 1.8)))):
            y = 262 + 34 * row
            a, dy = rise(now, t0)
            label(cv, L, y + dy, name, a, WHITE, 6.6, tracking=1.4, key="b")
            for k in range(count):
                g = fade_in(now, t0 + 0.05 * k, 0.15)
                x = L + 140 + k * 17
                cv.rect(x, y - 9, x + 12, y + 3, col, 0.9 * g)
        # signal vs noise, on one scale
        x0, x1 = L, R
        full = x1 - x0
        vmax = float(E["vol_range"].split("–")[1].rstrip("%"))
        lo, hi = (float(v) for v in E["diff_range"].rstrip("%").split("–"))
        g = ease_in_out(ramp(now, T("c12", 2.0), 0.8))
        a, dy = rise(now, T("c12", 1.6))
        label(cv, L, 352 + dy, "SIGNAL · INTEREST GAP A YEAR", a, GREEN, 6.0, tracking=1.4, key="b")
        cv.rect(x0, 360, x1, 378, DARK_TRACK, a)
        cv.rect(x0 + full * lo / vmax, 360, x0 + full * hi / vmax * g, 378, GREEN, 0.92 * a)
        cv.text(x0 + full * hi / vmax + 6, 375, E["diff_range"], "xb", 9.0, WHITE, fade_in(now, T("c12", 2.8), 0.2))
        g2 = ease_in_out(ramp(now, T("c13", 0.4), 0.8))
        a, dy = rise(now, T("c13", 0.1))
        vl = float(E["vol_range"].split("–")[0])
        label(cv, L, 404 + dy, "NOISE · PRICE SWINGS A YEAR", a, RED, 6.0, tracking=1.4, key="b")
        cv.rect(x0, 412, x1, 430, DARK_TRACK, a)
        cv.rect(x0, 412, x0 + full * g2, 430, RED, 0.92 * a)
        cv.rect(x0 + full * vl / vmax, 412, x1, 430, WHITE, 0.18 * a)  # the range's spread
        cv.text(x1, 446, E["vol_range"], "xb", 9.0, WHITE, fade_in(now, T("c13", 1.2), 0.2), anchor="rs")
        # many small signals together: bars stack into one that stands above the noise line
        a0 = fade_in(now, T("c14", 0.0), 0.4)
        if a0 > 0:
            illustration(cv, a0, 470)
            base, line_y = 600.0, 530.0
            cv.line([(L, line_y), (R, line_y)], RED, 0.8 * a0, 0.8)
            label(cv, R, line_y - 6, "THE NOISE", a0, RED, 5.0, anchor="rs", tracking=1.2, key="b")
            k = int(m * ease_in_out(ramp(now, T("c14", 0.3), 1.8)))
            for i in range(k):
                y1 = base - 4.0 * (i + 1)
                cv.rect(L + 40, y1, L + 140, y1 + 3.2, GREEN, 0.9)
            if 0 < k < m:
                spark(cv, L + 140, base - 4.0 * k, 1.0, now)
            label(cv, L + 160, base, "ONE PAIR: TINY", a0, GREY, 5.6, tracking=1.2, key="b")
            a1, dy = rise(now, T("c14", 2.2))
            label(cv, L + 160, base - 72 + dy, "MANY TOGETHER: ABOVE THE NOISE?", a1, GREEN, 5.6, tracking=1.2, key="b")


@dataclass
class Fix:
    key: str = "fix"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [("THE FIX:", T("c15", -0.1), GREEN), ("MORE PAIRS.", T("c15", 0.5), WHITE)])
        n = E.value("next_pairs")
        old = E.value("n_pairs")
        a0 = fade_in(now, T("c16", 0.2), 0.4)
        label(cv, R, 250, "ONE SQUARE PER PAIR · ILLUSTRATION", a0, GREY, 4.6, anchor="rs", tracking=1.2)
        for i in range(n):
            r, c = divmod(i, 8)
            x, y = L + 6 + c * 58, 270 + r * 34
            g = ease_out(ramp(now, T("c16", 0.4 + 0.06 * i), 0.3))
            col = WHITE if i < old else GREEN
            pulse = 0.75 + 0.25 * np.sin(3 * now - 0.4 * c - r) if i >= old else 0.9
            cv.rect(x, y + 8 * (1 - g), x + 46, y + 22, col, pulse * g)
        a, dy = rise(now, T("c16", 1.4))
        label(cv, L, 384 + dy, f"{E['next_pairs']} PAIRS · INCLUDING ONES WITHOUT THE DOLLAR", a, WHITE, 6.4, tracking=1.4, key="b")
        a, dy = rise(now, T("c16", 2.4))
        tag(cv, L, 412 + dy, "NOT YET RUN", RED, a, 7.0)
        # the number that decides it, read before any score
        a, dy = rise(now, T("c17", 0.0))
        label(cv, L, 460 + dy, "FIRST NUMBER TO READ: HOW FAR APART THE RATES ARE", a, GREY, 5.6, tracking=1.4, key="b")
        for k, (word, col, t0) in enumerate((("RATES CLOSE TOGETHER: NOTHING TO TRADE", RED, 0.4),
                                             ("RATES SPREAD OUT: WORTH A REAL TEST", GREEN, 1.6))):
            a, dy = rise(now, T("c17", t0))
            tag(cv, L, 494 + 30 * k + dy, word, col, a, 7.0)


@dataclass
class Verdict:
    key: str = "verdict"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t_in = T.scene_in("verdict")
        background_chart(cv, now, t_in - 4.0, t_in + 10.0, 0.20)
        kinetic(cv, now, L, 190, "EITHER WAY, WE LEARN.", T("c18", 0.0), 16.0, GREY, GREEN)
        size = fit(cv, "YOU CAN EXPLAIN", "xb", 490)
        y = 270.0
        kinetic(cv, now, L, y, "A FAILURE", T("c19", 0.6), size, WHITE, GREEN)
        kinetic(cv, now, L, y + size * 1.15, "YOU CAN EXPLAIN", T("c19", 1.0), size, WHITE, GREEN)
        kinetic(cv, now, L, y + size * 2.5, "IS A MAP,", T("c19", 1.8), size, GREEN, WHITE)
        kinetic(cv, now, L, y + size * 3.65, "NOT A DEAD END.", T("c19", 2.3), size, GREEN, WHITE)


@dataclass
class EndCard:
    key: str = "end"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t0 = T("c20", -0.55)
        background_chart(cv, now, t0 - 11.0, t0 + 6.0, 0.16)
        a, dy = rise(now, t0 + 0.15)
        g = ease_out(ramp(now, t0 + 0.1, 0.6))
        cv.rect(L, 318, L + 2.0, 318 + 62 * g, GREEN, a)
        label(cv, L + 14, 346 + dy, "AURUM", a, WHITE, 22.0, tracking=8.0, key="xb")
        label(cv, L + 15, 366 + dy, "QUANTITATIVE RESEARCH", a, GREY, 7.4, tracking=3.2)
        a2, dy2 = rise(now, t0 + 0.9)
        label(cv, L + 15, 428 + dy2, "RESEARCH  ·  BARAR-ZENIN FINDINGS", a2, WHITE, 8.6, tracking=2.8, key="b")
        label(cv, L + 15, 444 + dy2, "ASK WHY IT FAILED", a2, GREEN, 7.4, tracking=2.4, key="b")
        label(cv, L + 15, 458 + dy2, "NOT TRADING OR FINANCIAL ADVICE", a2, GREY, 7.4, tracking=2.4)


__all__ = ["ClueOne", "ClueTwo", "EndCard", "Fix", "Hook", "Idea", "Verdict"]
