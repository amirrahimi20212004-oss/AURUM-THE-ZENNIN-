"""Episode 05's scenes: seven checks, each shown with one of Aurum's own results.

Every keyframe is written against the narration line it illustrates. Every
figure is a claim from project/evidence.json (the earlier episodes' evidence,
re-extracted, plus BARAR-ZENIN's bug table). Components, sizes, colours and
easing are episode 01's (gsv); layouts follow episodes 02-04. The two drawings
that are not data (the rule cards, the coin-flip dot field's order) say so.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from gsv import chart as ch
from gsv.core import GREEN, GREY, RED, WHITE, Canvas, ease_in_out, ease_out, fade_in, ramp
from gsv.scenes import L, R, label, rise
from gsv.scenes2 import BAR_FILL, DARK_TRACK, background_chart, fit

from .data import E

HEAD_SIZE = 21.15
STEP_WORDS = ["ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN"]


def headline(cv: Canvas, now: float, lines: list[tuple[str, float, str]], y: float = 177.0, size: float = HEAD_SIZE) -> None:
    for text, t0, col in lines:
        a, dy = rise(now, t0)
        cv.text(L, y + dy, text, "xb", size, col, a)
        y += size * 1.16


def chip(cv: Canvas, x: float, y: float, word: str, col: str, a: float, size: float = 5.6) -> None:
    """A solid colour bar and white text, as on the end card. Small coloured text
    blurs off the palette in 4:2:0 video; a bar and white text stay on it."""
    cv.rect(x, y - 7.5, x + 3, y + 3, col, a)
    label(cv, x + 8, y, word, a, WHITE, size, tracking=1.2, key="b")


def step_head(cv: Canvas, now: float, T, n: int, line1: str, line2: str, cue: str) -> None:  # noqa: N803
    """CHECK <N> chip and a two-tone headline, on the line that names the check."""
    a, dy = rise(now, T(cue, -0.25))
    chip(cv, L, 150 + dy, f"CHECK {STEP_WORDS[n - 1]} · OF SEVEN", GREEN, a)
    headline(cv, now, [(line1, T(cue, 0.0), WHITE), (line2, T(cue, 0.5), GREY)])


def bar_row(cv: Canvas, now: float, y: float, name: str, cid: str, vmax: float, t0: float, col: str, x1: float = R - 80) -> None:
    a, dy = rise(now, t0 - 0.15)
    if a <= 0:
        return
    label(cv, L, y - 7 + dy, name, a, WHITE, 6.4, tracking=2.0, key="b")
    cv.rect(L, y, x1, y + 10, DARK_TRACK, a)
    g = ease_in_out(ramp(now, t0, 0.8))
    cv.rect(L, y, L + (x1 - L) * E.value(cid) / vmax * g, y + 10, col, 0.9 * a)
    cv.text(R, y + 11 + dy, E[cid], "xb", 14.0, WHITE, a, anchor="rs")


def unequal(cv: Canvas, now: float, top: str, bottom: str, t0: float, y: float) -> None:
    tsize = fit(cv, "HIGH RECLAIM RATE", "b", 248, 3.2)
    a, dy = rise(now, t0)
    label(cv, L, y + dy, top, a, WHITE, tsize, tracking=3.2, key="b")
    a, dy = rise(now, t0 + 0.35)
    cv.text(L + 1, y + 44 + dy, "≠", "xb", 24.0, GREEN, a)
    a, dy = rise(now, t0 + 0.7)
    label(cv, L, y + 72 + dy, bottom, a, WHITE, tsize, tracking=3.2, key="b")


# =========================================================================================


@dataclass
class Hook:
    key: str = "hook"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        background_chart(cv, now, -4.0, 14.0, 0.22)
        big = fit(cv, "FOUND AN EDGE?", "xb", 470)
        a, dy = rise(now, 0.2)
        cv.text(L, 262 + dy, "FOUND AN EDGE?", "xb", big, WHITE, a)
        a, dy = rise(now, T("c02", 0.0))
        cv.text(L, 262 + big * 0.9 + dy, "HOW TO KNOW IF IT'S REAL.", "xb", big * 0.52, GREY, a)
        for k in range(7):
            a, dy = rise(now, T("c02", 1.6 + 0.12 * k))
            x = L + k * 74
            cv.frame_rect(x, 380 + dy, x + 60, 440 + dy, GREY, 0.7 * a, w=0.8)
            label(cv, x + 30, 456 + dy, STEP_WORDS[k], a, GREY, 5.0, anchor="ms", tracking=1.4, key="b")
        a, dy = rise(now, T("c03", 0.2))
        label(cv, L, 520 + dy, f"AURUM'S RESEARCH LOG: {E['e2_log_families']} IDEAS", a, WHITE, 8.0, tracking=2.0, key="b")
        a, dy = rise(now, T("c03", 1.8))
        label(cv, L, 540 + dy, "NONE PROVEN", a, RED, 8.0, tracking=2.0, key="b")


@dataclass
class Rules:
    key: str = "rules"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        step_head(cv, now, T, 1, "WRITE THE RULES", "BEFORE YOU TEST.", "c04")
        rule = [f"BUY AT {E['e2_rule_open_12h']} IF …", "SAFETY EXIT AT …", "OUT AT …"]
        for j, (x0, title, col, t0) in enumerate(((L, "FIXED BEFORE TESTING", GREEN, T("c04", 0.8)),
                                                    (300.0, "TWEAKED AFTER", RED, T("c05", 0.2)))):
            a, dy = rise(now, t0)
            if a <= 0:
                continue
            y0 = 270.0
            cv.rect(x0, y0 + dy, x0 + 240, y0 + 170 + dy, "#11151A", 0.92 * a)
            cv.frame_rect(x0, y0 + dy, x0 + 240, y0 + 170 + dy, col, 0.8 * a, w=0.9)
            label(cv, x0 + 10, y0 + 18 + dy, title, a, col, 6.0, tracking=1.6, key="b")
            for k, text in enumerate(rule):
                yy = y0 + 46 + 26 * k + dy
                if j == 1:  # the tweaked card never holds still: its rules keep changing
                    jit = np.sin(3.0 * (now - t0) + 1.7 * k)
                    cv.rect(x0 + 10, yy - 7, x0 + 10 + 120 + 70 * jit, yy + 1, BAR_FILL, 0.6 * a)
                else:
                    label(cv, x0 + 10, yy, text, a, WHITE, 5.4, tracking=1.2)
            if j == 0:  # a padlock: the shackle, then the body
                g = ease_out(ramp(now, t0 + 0.5, 0.4))
                lx, ly = x0 + 210, y0 + 140 + dy
                cv.rect(lx - 12, ly - 8, lx + 12, ly + 10, GREEN, 0.9 * a * g)
                cv.frame_rect(lx - 8, ly - 22 + 6 * (1 - g), lx + 8, ly - 6, GREEN, a * g, w=1.6)
        a, dy = rise(now, T("c05", 2.4))
        label(cv, 300, 466 + dy, "ALWAYS FINDS SOMETHING", a, RED, 6.4, tracking=1.6, key="b")
        if now >= T("c05", 2.8):
            g = ease_out(ramp(now, T("c05", 2.8), 0.3))
            cv.line([(300, 270), (300 + 240 * g, 270 + 170 * g)], RED, 0.8, 1.4)
        label(cv, L, 600, "ILLUSTRATION · THE RULE FIXED IN ADVANCE IS AURUM'S OPENING-MOVE RULE",
              fade_in(now, T("c04", 1.0), 0.4), GREY, 4.6, tracking=1.2)


@dataclass
class Rivals:
    key: str = "rivals"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        step_head(cv, now, T, 2, "BEAT A COIN FLIP,", "AND BUY-AND-HOLD.", "c06")
        a, dy = rise(now, T("c06", 1.2))
        label(cv, L, 270 + dy, "THE SCORE · WHAT YOU EARN FOR THE BUMPS · CRYPTO, COSTS CHARGED", a, GREY, 5.0, tracking=1.4)
        vmax = E.value("e3_c_bh_hi") * 1.1
        bar_row(cv, now, 316, "RANDOM GUESS", "e3_c_null_hi", vmax, T("c06", 1.6), BAR_FILL)
        bar_row(cv, now, 364, "BEST IDEA (MOMENTUM)", "e3_c_mom_hi", vmax, T("c07", 0.4), BAR_FILL)
        bar_row(cv, now, 412, "JUST BUY AND HOLD", "e3_c_bh_hi", vmax, T("c07", 1.4), GREEN)
        a, dy = rise(now, T("c07", 2.4))
        label(cv, L, 470 + dy, "HOLDING BEAT EVERY IDEA WE TRIED", a, GREEN, 7.0, tracking=1.8, key="b")


@dataclass
class Costs:
    key: str = "costs"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        step_head(cv, now, T, 3, "MEASURE COSTS.", "DON'T GUESS THEM.", "c08")
        a, dy = rise(now, T("c08", 1.2))
        label(cv, L, 270 + dy, "THE GAP BETWEEN BUY AND SELL PRICES · GOLD · PER OUNCE", a, GREY, 5.0, tracking=1.4)
        vmax = E.value("e4_med") * 1.15
        bar_row(cv, now, 316, "WE GUESSED", "e4_assumed", vmax, T("c09", 0.4), BAR_FILL)
        bar_row(cv, now, 364, "WE MEASURED", "e4_med", vmax, T("c09", 2.6), RED)
        a, dy = rise(now, T("c09", 3.6))
        cv.text(L, 440 + dy, E["e4_ratio"], "xb", 40.0, WHITE, a, tracking=-0.6)
        label(cv, L + 110, 430 + dy, "WHAT WE HAD BUDGETED", a, GREY, 6.4, tracking=1.8, key="b")


@dataclass
class Unseen:
    key: str = "unseen"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        step_head(cv, now, T, 4, "TEST ON DATA", "IT HAS NEVER SEEN.", "c10")
        lo, hi = 0.30, 0.62
        for j, (k, title, off, col) in enumerate((("w1", "FIRST PERIOD", 0.6, GREEN), ("w2", "SECOND PERIOD", 2.0, RED))):
            y = 290.0 + 150 * j
            t0 = T("c11", off)
            a, dy = rise(now, t0 - 0.4)
            if a <= 0:
                continue
            label(cv, L, y + dy, f"{title} · {E[f'e3_{k}_years']}", a, WHITE, 6.4, tracking=1.8, key="b")
            xa, xb = L + 40, R - 110

            def Y(v: float, y=y) -> float:  # noqa: N802
                return y + 100 - (v - lo) / (hi - lo) * 90

            va, vb = E.value(f"e3_{k}_s_none"), E.value(f"e3_{k}_s_vt")
            cv.dot(xa, Y(va), 3.0, WHITE, a)
            cv.text(xa - 10, Y(va) + 6, E[f"e3_{k}_s_none"], "xb", 12.0, WHITE, a, anchor="rs")
            label(cv, xa, y + 122 + dy, "WITHOUT THE FIX", a, GREY, 4.6, anchor="ms", tracking=1.4)
            label(cv, xb, y + 122 + dy, "WITH THE FIX", a, GREY, 4.6, anchor="ms", tracking=1.4)
            g = ease_in_out(ramp(now, t0, 0.9))
            if g > 0:
                cv.line([(xa, Y(va)), (xa + (xb - xa) * g, Y(va) + (Y(vb) - Y(va)) * g)], col, 0.95, 1.4)
                cv.dot(xa + (xb - xa) * g, Y(va) + (Y(vb) - Y(va)) * g, 3.0, col, 1.0)
            if g >= 1:
                a2, dy2 = rise(now, t0 + 0.9)
                cv.text(xb + 10, Y(vb) + 6 + dy2, E[f"e3_{k}_s_vt"], "xb", 12.0, WHITE, a2)
                label(cv, xb + 10, Y(vb) + 18 + dy2, "UP" if col == GREEN else "DOWN", a2, col, 5.0, tracking=1.4, key="b")


@dataclass
class Luck:
    key: str = "luck"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        step_head(cv, now, T, 5, "CHECK IT", "ISN'T LUCK.", "c12")
        n, ge = E.value("e2_rand_draws"), E.value("e2_rand_ge")
        cols, x0, y0, sx, sy = 40, L + 4, 272.0, 12.85, 11.0
        k_shown = int(n * ease_in_out(ramp(now, T("c12", 0.8), 2.4)))
        dim = ease_in_out(ramp(now, T("c13", 2.4), 0.9))
        lucky = set(np.random.default_rng(5).choice(n, ge, replace=False).tolist())
        for i in range(k_shown):
            r, c = divmod(i, cols)
            hit = i in lucky
            a = 1.0 if hit else 0.8 - 0.55 * dim
            cv.dot(x0 + c * sx, y0 + r * sy, 2.6 if hit and dim > 0 else 2.0, WHITE if hit and dim > 0 else BAR_FILL, a)
        a, dy = rise(now, T("c12", 1.0))
        label(cv, L, 258 + dy, f"{E['e2_rand_draws']} COIN-FLIP COPIES OF OUR BEST IDEA · ONE DOT EACH", a, GREY, 5.0, tracking=1.3)
        a, dy = rise(now, T("c13", 3.0))
        cv.text(L, 590 + dy, f"BEAT {E['e2_rand_beat']} OF {E['e2_rand_draws']}", "xb", 22.0, WHITE, a)
        label(cv, L, 606 + dy, f"THE {E['e2_rand_ge']} STILL LIT DID AS WELL · DOT ORDER IS AN ILLUSTRATION", a, GREY, 5.0, tracking=1.3)


@dataclass
class Tail:
    key: str = "tail"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        step_head(cv, now, T, 6, "TAKE AWAY YOUR", "BEST FEW TRADES.", "c14")
        gx0, gx1, gy = L, R, 400.0
        vlo, vhi = -10.0, 60.0

        def GX(v: float) -> float:  # noqa: N802
            return gx0 + (v - vlo) / (vhi - vlo) * (gx1 - gx0)

        ag = fade_in(now, T("c14", 1.0), 0.4)
        label(cv, L, gy - 40, f"AVERAGE PER TRADE, RISKING {E['e2_stake_usd']} · OUR CLOSEST IDEA", ag, GREY, 5.0, tracking=1.4)
        cv.rect(gx0, gy - 2, gx1, gy + 2, DARK_TRACK, ag)
        cv.rect(GX(0) - 0.5, gy - 8, GX(0) + 0.5, gy + 8, GREY, ag)
        label(cv, GX(0), gy + 18, "$0", ag, GREY, 5.0, anchor="ms", tracking=1.0)
        v0, v1 = E.value("e2_usd_base"), E.value("e2_usd_ex_top1")
        s = ease_in_out(ramp(now, T("c15", 0.6), 1.2))
        xv = GX(v0 + (v1 - v0) * s)
        col = WHITE if s < 0.5 else RED
        cv.rect(xv - 1.4, gy - 12, xv + 1.4, gy + 12, col, ag)
        a1 = ag * (1 - ease_in_out(ramp(now, T("c15", 0.5), 0.3)))
        label(cv, xv, gy - 18, f"ALL TRADES {E['e2_usd_base']}", a1, WHITE, 6.0, anchor="ms", tracking=1.2, key="b")
        a2, dy = rise(now, T("c15", 1.9))
        label(cv, xv, gy - 18 + dy, f"WITHOUT THE BEST {E['e2_top1_pct']}: {E['e2_usd_ex_top1']}", a2, RED, 6.0, anchor="ms", tracking=1.2, key="b")
        a3, dy = rise(now, T("c15", 2.5))
        label(cv, L, 470 + dy, f"JUST {E['e2_top1_n']} TRADES CARRIED IT", a3, WHITE, 8.0, tracking=2.0, key="b")


@dataclass
class Bug:
    key: str = "bug"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        step_head(cv, now, T, 7, "LOOKS AMAZING?", "LOOK FOR THE BUG.", "c16")
        a, dy = rise(now, T("c17", 0.5))
        big = fit(cv, "+245%", "xb", 300)
        cv.text(L, 380 + dy, E["bug_pct"], "xb", big, GREEN if now < T("c17", 3.6) else GREY, a)
        a2, dy2 = rise(now, T("c17", 1.6))
        label(cv, L, 404 + dy2, "ON MADE-UP PRICES WITH NO TREND AT ALL", a2, GREY, 6.0, tracking=1.6, key="b")
        if now >= T("c17", 3.6):
            g = ease_out(ramp(now, T("c17", 3.6), 0.3))
            cv.line([(L - 4, 360), (L - 4 + 320 * g, 360 - 30 * g)], RED, 1.0, 2.0)
            ch.ring(cv, L + 330, 330, now, T("c17", 3.7), RED, 1.0, r=5.0)
            a3, dy3 = rise(now, T("c17", 3.7))
            chip(cv, L + 345, 334 + dy3, "A BUG", RED, a3, 8.0)
        for k, (text, off) in enumerate(((f"{E['bugs']} BUGS FOUND BY REAL DATA", 0.3), (E["bugs_silent"], 1.2))):
            a, dy = rise(now, T("c18", off))
            label(cv, L, 470 + 20 * k + dy, text, a, WHITE if k == 0 else RED, 8.0, tracking=2.0, key="b")


VERDICT_ROWS = [  # the opening-drift idea (episode 02) against the seven checks
    ("RULES FIXED BEFORE TESTING", "YES", GREEN),
    ("BEAT A COIN FLIP", f"{E['e2_rand_beat']} OF {E['e2_rand_draws']}", GREEN),
    ("YEARS IT HAD NEVER SEEN", f"{E['e2_usd_ho']} A TRADE", GREEN),
    ("REAL COSTS MEASURED", "NOT YET", GREY),
    ("WITHOUT ITS BEST TRADES", E["e2_usd_ex_top1"], RED),
    ("ENOUGH DATA TO BE SURE", f"NEEDS ~{E['e2_years_needed']} YEARS", RED),
]


@dataclass
class Verdict:
    key: str = "verdict"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t_in = T.scene_in("verdict")
        background_chart(cv, now, t_in - 4.0, t_in + 12.0, 0.18)
        headline(cv, now, [("OUR CLOSEST IDEA,", T("c19", -0.1), WHITE), ("CHECKED.", T("c19", 0.5), GREY)])
        a, dy = rise(now, T("c19", 0.3))
        label(cv, R, 173 + dy, "THE OPENING MOVE · AURUM P911 · P912", a, GREY, 5.0, anchor="rs", tracking=1.6)
        for k, (what, state, col) in enumerate(VERDICT_ROWS):
            a, dy = rise(now, T("c19", 0.8 + 0.35 * k))
            y = 262 + 30 * k
            label(cv, L, y + dy, what, a, WHITE, 6.4, tracking=1.8, key="b")
            label(cv, R, y + dy, state, a, col, 6.4, anchor="rs", tracking=1.8, key="b")
            cv.line([(L, y + 10), (R, y + 10)], GREY, 0.12 * a, 0.5)
        unequal(cv, now, "PASSED SOME", "PROVEN", T("c20", 0.0), 470.0)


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
        label(cv, L + 15, 428 + dy2, "TRY TO PROVE YOURSELF WRONG, FIRST", a2, WHITE, 8.6, tracking=2.4, key="b")
        label(cv, L + 15, 444 + dy2, "RESEARCH · AURUM P911 · P912 · M90 · BARAR-ZENIN", a2, GREY, 7.4, tracking=2.0)
        label(cv, L + 15, 458 + dy2, "NOT TRADING ADVICE · PAST DATA", a2, GREY, 7.4, tracking=2.4)


__all__ = ["Bug", "Costs", "EndCard", "Hook", "Luck", "Rivals", "Rules", "Tail", "Unseen", "Verdict"]
