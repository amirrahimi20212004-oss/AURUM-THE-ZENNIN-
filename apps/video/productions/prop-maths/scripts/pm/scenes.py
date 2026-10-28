"""Episode 06's scenes: the deal, the risk dial, the lottery, the reality check.

Every keyframe is written against the narration line it illustrates. Every
figure is a claim from project/evidence.json (Aurum P910's simulation and
P909's industry figures). Components, sizes, colours and easing are episode
01's (gsv); layouts follow episodes 02-05. The payoff shape and the order of
the 100 trader dots are illustrations and say so.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from gsv import chart as ch
from gsv.core import GREEN, GREY, RED, WHITE, Canvas, ease_in_out, ease_out, fade_in, ramp
from gsv.scenes import L, R, label, rise
from gsv.fx import kinetic, spark
from gsv.scenes2 import BAR_FILL, DARK_TRACK, background_chart, fit

from .data import E

HEAD_SIZE = 26.0  # larger than the series' 21.15: the upgrade's kinetic headlines


def headline(cv: Canvas, now: float, lines: list[tuple[str, float, str]], y: float = 177.0, size: float = HEAD_SIZE) -> None:
    """The series headline, built word by word with a light streak (gsv/fx.kinetic)."""
    for text, t0, col in lines:
        kinetic(cv, now, L, y, text, t0, size, col, GREEN)
        y += size * 1.16


def meta(cv: Canvas, now: float, t0: float, text: str) -> None:
    a, dy = rise(now, t0)
    label(cv, R, 173 + dy, text, a, GREY, 5.0, anchor="rs", tracking=1.6)


def tag(cv: Canvas, x: float, y: float, word: str, col: str, a: float, size: float = 5.6) -> None:
    """Episode 05's chip: a solid bar and white text (stays on the palette in 4:2:0)."""
    cv.rect(x, y - 7.5, x + 3, y + 3, col, a)
    label(cv, x + 8, y, word, a, WHITE, size, tracking=1.2, key="b")


def pair(cv: Canvas, now: float, left: str, right: str, t0: float, y: float, col: str, size: float) -> None:
    a, dy = rise(now, t0)
    cv.text(L, y + dy, left, "xb", size, GREY, a)
    a, dy = rise(now, t0 + 0.6)
    cv.text(R, y + dy, right, "xb", size, col, a, anchor="rs")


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
        big = fit(cv, "BEAT THE PROP FIRMS", "xb", 490)
        kinetic(cv, now, L, 262, "BEAT THE PROP FIRMS", 0.15, big, WHITE, GREEN, per_word=0.16)
        kinetic(cv, now, L, 262 + big * 1.15, "WITH MATHS?", T("c01", 1.0), big, GREEN, WHITE, per_word=0.2)
        if now >= T("c02", 0.8):
            g = ease_out(ramp(now, T("c02", 0.8), 1.8))
            n = E.value("n_sims")
            txt = E["n_sims"] if g >= 1 else f"{int(n * g):,}"
            cv.text(L, 420, txt, "xb", 40.0, WHITE, fade_in(now, T("c02", 0.8), 0.2), tracking=-0.6)
            a, dy = rise(now, T("c02", 1.6))
            label(cv, L, 440 + dy, f"SIMULATED TRADERS · PER SETTING · A {E['account']} CHALLENGE", a, GREY, 6.0, tracking=1.6, key="b")


@dataclass
class Deal:
    key: str = "deal"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [("THE DEAL.", T("c03", -0.1), WHITE)])
        # the ticket
        a, dy = rise(now, T("c03", 1.2))
        cv.rect(L, 222 + dy, L + 200, 290 + dy, "#11151A", 0.92 * a)
        cv.frame_rect(L, 222 + dy, L + 200, 290 + dy, WHITE, 0.6 * a, w=0.8)
        label(cv, L + 12, 242 + dy, "CHALLENGE FEE", a, GREY, 5.4, tracking=1.6, key="b")
        gf = ease_out(ramp(now, T("c03", 1.6), 1.6))
        cv.text(L + 12, 278 + dy, E["fee"] if gf >= 1 else f"${int(E.value('fee') * gf)}", "xb", 28.0, WHITE, a)
        # the rules
        for k, (name, val, col) in enumerate((
            ("TARGET", f"+{E['target']}", GREEN),
            ("MAX LOSS", E["max_loss"], RED),
            ("DAILY LOSS", E["daily_loss"], RED),
        )):
            a, dy = rise(now, T("c04", 0.3 + 0.7 * k))
            y = 236 + 24 * k
            label(cv, 270, y + dy, name, a, GREY, 6.0, tracking=1.6, key="b")
            cv.text(R, y + 2 + dy, val, "xb", 11.0, col, a, anchor="rs")
        # the shape of the deal: loss capped at the fee, payouts not
        x0, x1, yz, top = L, R, 470.0, 340.0
        a0 = fade_in(now, T("c05", -0.2), 0.4)
        cv.line([(x0, yz), (x1, yz)], GREY, 0.45 * a0, 0.6)
        label(cv, x0, yz - 6, "$0", a0, GREY, 4.8, tracking=1.0)
        label(cv, x0, 330, "WHAT YOU END UP WITH · ILLUSTRATION", a0, GREY, 4.8, tracking=1.4)
        xk = x0 + (x1 - x0) * 0.55
        yf = yz + 34
        g1 = ease_in_out(ramp(now, T("c05", 0.3), 1.0))
        if g1 > 0:
            cv.line([(x0, yf), (x0 + (xk - x0) * g1, yf)], RED, 0.95, 1.6)
            spark(cv, x0 + (xk - x0) * g1, yf, 1.0 - ramp(now, T("c05", 1.3), 0.4), now)
            a, dy = rise(now, T("c05", 0.8))
            label(cv, x0, yf + 16 + dy, f"WORST CASE: LOSE THE FEE ({E['fee']})", a, RED, 6.0, tracking=1.4, key="b")
        g2 = ease_in_out(ramp(now, T("c05", 2.0), 1.2))
        if g2 > 0:
            xe = xk + (x1 - xk) * g2
            cv.line([(xk, yf), (xe, yf - (yf - top) * g2)], GREEN, 0.95, 1.6)
            spark(cv, xe, yf - (yf - top) * g2, 1.0 - ramp(now, T("c05", 3.2), 0.4), now, 1.2)
            a, dy = rise(now, T("c05", 2.6))
            label(cv, x1, top + 14 + dy, "PAYOUTS: NO CAP", a, GREEN, 6.0, anchor="rs", tracking=1.4, key="b")


RISK = ["r025", "r050", "r100", "r140"]


@dataclass
class Risk:
    key: str = "risk"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [("HOW MUCH", T("c06", -0.1), WHITE), ("TO RISK PER TRADE?", T("c06", 0.4), GREY)])
        meta(cv, now, T("c06", 0.6), "ZERO SKILL · AVERAGE PER TICKET, AFTER THE FEE")
        x0, x1, yz = L, R, 470.0
        vmax = 2400.0
        h = 150.0
        w = (x1 - x0) / 4
        a0 = fade_in(now, T("c06", 0.8), 0.4)
        cv.line([(x0, yz), (x1, yz)], GREY, 0.5 * a0, 0.6)
        starts = {"r025": T("c07", 0.5), "r050": T("c09", 0.6), "r100": T("c09", 1.4), "r140": T("c09", 2.2)}
        for k, cid in enumerate(RISK):
            xc = x0 + w * (k + 0.5)
            a, dy = rise(now, T("c06", 1.0 + 0.2 * k))
            label(cv, xc, yz + 76 + dy, E[f"{cid}_risk"], a, WHITE, 8.0, anchor="ms", tracking=1.2, key="b")
            label(cv, xc, yz + 88 + dy, "A TRADE", a, GREY, 4.6, anchor="ms", tracking=1.2)
            g = ease_in_out(ramp(now, starts[cid] + (1.2 if cid == "r025" else 0.0), 0.8))
            if g <= 0:
                continue
            v = E.value(f"{cid}_ev")
            hh = h * abs(v) / vmax * g
            col = GREEN if v > 0 else RED
            if 0 < g < 1:
                spark(cv, xc, yz - hh if v > 0 else yz + hh, 1.0, now, 1.1)
            if v > 0:
                cv.rect(xc - 34, yz - hh, xc + 34, yz, col, 0.9)
                if cid == "r140" and now >= T("c10", 0.6):  # a slow light sweep holds the beat (motion design, not data)
                    ys = yz - ((now - T("c10", 0.6)) * 90.0) % (hh + 30)
                    cv.rect(xc - 34, max(yz - hh, ys - 10), xc + 34, min(yz, ys + 10), WHITE, 0.25)
            else:
                cv.rect(xc - 34, yz, xc + 34, yz + hh, col, 0.9)
                if cid == "r025" and T("c07", 2.5) <= now < T("c09", 0.6):  # same sweep, downward
                    ys = yz + ((now - T("c07", 2.5)) * 40.0) % (hh + 20)
                    cv.rect(xc - 34, max(yz, ys - 6), xc + 34, min(yz + hh, ys + 6), WHITE, 0.3)
            if g >= 1:
                ty = yz - hh - 8 if v > 0 else yz + hh + 18
                cv.text(xc, ty, E[f"{cid}_ev"], "xb", 10.0, WHITE, 1.0, anchor="ms")
        # the safe end: almost nobody finishes
        if now >= T("c07", 1.4):
            a, dy = rise(now, T("c07", 1.4))
            xc = x0 + w * 0.5
            label(cv, x0, 300 + dy, f"AT {E['r025_risk']}: {E['r025_open']} STILL SHORT OF", a, WHITE, 6.4, tracking=1.6, key="b")
            label(cv, x0, 312 + dy, "THE TARGET A YEAR LATER", a, WHITE, 6.4, tracking=1.6, key="b")
            ch.ring(cv, xc, yz + 30, now, T("c07", 1.8), RED, 1.0 - fade_in(now, T("c09", 0.0), 0.4), r=6.0)
        # the aggressive end, at zero skill
        if now >= T("c10", 0.3):
            xc = x0 + w * 3.5
            a, dy = rise(now, T("c10", 0.6))
            label(cv, R, 318 + dy, "ZERO SKILL · ON PAPER", a, GREEN, 7.0, anchor="rs", tracking=1.8, key="b")
            a2, dy2 = rise(now, T("c10", 2.6))
            label(cv, R, 304 + dy2, "AVERAGE PER TICKET, AFTER THE FEE", a2, WHITE, 5.6, anchor="rs", tracking=1.4, key="b")
            _ = xc


@dataclass
class Lottery:
    key: str = "lottery"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [("THE AVERAGE", T("c11", -0.1), WHITE), ("HIDES SOMETHING.", T("c11", 0.5), GREY)])
        meta(cv, now, T("c11", 0.3), f"{E['r140_risk']} A TRADE · ZERO SKILL")
        lose = E.value("r140_lose_n")
        rng = np.random.default_rng(6)
        order = rng.permutation(100)
        red = set(order[:lose].tolist())
        g = ease_in_out(ramp(now, T("c11", 1.6), 1.6))
        for i in range(100):
            r, c = divmod(i, 10)
            x, y = L + 22 + c * 40, 262 + r * 26
            turned = i in red and (order.tolist().index(i) / lose) <= g
            pulse = 0.85 + 0.15 * np.sin(2.2 * (now - T("c11", 0.0)) - 0.4 * c) if not turned else 1.0
            cv.dot(x, y, 6.0, RED if turned else GREEN, pulse)
        a, dy = rise(now, T("c11", 3.0))
        tag(cv, L, 538 + dy, f"{E['r140_loss']} LOSE THE FEE", RED, a, 7.0)
        a, dy = rise(now, T("c12", 0.4))
        tag(cv, L, 562 + dy, f"THE LUCKIEST TENTH: {E['r140_p90']} OR MORE", GREEN, a, 7.0)
        a, dy = rise(now, T("c12", 2.6))
        label(cv, L, 600 + dy, "A LOTTERY TICKET, WITH GOOD ODDS · ON PAPER", a, WHITE, 7.0, tracking=1.8, key="b")
        label(cv, R, 248, "ONE DOT PER TRADER · ORDER IS AN ILLUSTRATION", fade_in(now, T("c11", 1.0), 0.4), GREY, 4.6, anchor="rs", tracking=1.2)


@dataclass
class Real:
    key: str = "real"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [("ON PAPER.", T("c13", -0.1), GREY), ("IN REALITY?", T("c13", 0.5), WHITE)])
        rows = (
            ("THE MATHS ASSUMES", "EVERY TRADE INDEPENDENT", "c14", 0.2, GREY),
            ("REAL MARKETS", "LOSING STREAKS, GAPS", "c14b", 0.2, RED),
            ("PAYOUTS REFUSED", "NOT MEASURED", "c15", 0.4, RED),
        )
        for k, (what, state, cue, off, col) in enumerate(rows):
            a, dy = rise(now, T(cue, off))
            y = 262 + 26 * k
            label(cv, L, y + dy, what, a, WHITE, 6.4, tracking=1.8, key="b")
            label(cv, R, y + dy, state, a, col, 6.4, anchor="rs", tracking=1.8, key="b")
        a, dy = rise(now, T("c15", 1.9))
        label(cv, R, 340 + dy, "HOW OFTEN? NOBODY MEASURES IT", a, GREY, 6.4, anchor="rs", tracking=1.8, key="b")
        a0 = fade_in(now, T("c16", 0.0), 0.4)
        label(cv, L, 372, "SIMULATED (ZERO SKILL, 1.4%) VS REAL INDUSTRY DATA", a0, GREY, 5.0, tracking=1.4)
        for k, (name, sim, real, off) in enumerate((("PASS", "r140_pass", "ind_pass", 1.0), ("EVER PAID", "r140_paid", "ind_paid", 3.0))):
            y = 408 + 70 * k
            a, dy = rise(now, T("c16", off - 0.3))
            if a <= 0:
                continue
            label(cv, L, y - 8 + dy, name, a, WHITE, 6.4, tracking=1.8, key="b")
            for j, (cid, col, tag_) in enumerate(((sim, BAR_FILL, "SIMULATED"), (real, RED, "REAL"))):
                yy = y + 16 * j
                g = ease_in_out(ramp(now, T("c16", off + 0.4 * j), 0.7))
                v = E.value(cid) * (100 if E.value(cid) < 1 else 1)
                cv.rect(L + 80, yy - 4, R - 60, yy + 6, DARK_TRACK, a)
                cv.rect(L + 80, yy - 4, L + 80 + (R - 60 - L - 80) * v / 50 * g, yy + 6, col, 0.9 * a)
                label(cv, L, yy + 4 + dy, tag_, a, GREY, 4.8, tracking=1.2)
                cv.text(R, yy + 7 + dy, E[cid], "xb", 10.0, WHITE, a, anchor="rs")


@dataclass
class Verdict:
    key: str = "verdict"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t_in = T.scene_in("verdict")
        background_chart(cv, now, t_in - 4.0, t_in + 12.0, 0.20)
        a, dy = rise(now, t_in + 0.6)
        label(cv, L, 160 + dy, "AURUM P910 · PROP-FIRM SIMULATION", a, GREY, 5.4, tracking=2.0)
        q = fit(cv, "WITH MATHS?", "xb", 230)
        pair(cv, now, "WITH MATHS?", "ON PAPER.", T("c17", 0.0), 230.0, GREY, q)
        pair(cv, now, "WITH SKILL?", "NOT YET.", T("c18", 0.0), 272.0, RED, q)
        a, dy = rise(now, T("c18b", 0.2))
        label(cv, L, 320 + dy, "SKILL MEASURED ABOVE ZERO IN OUR RESEARCH", a, WHITE, 6.2, tracking=1.8, key="b")
        label(cv, R, 320 + dy, "NONE YET", a, RED, 6.2, anchor="rs", tracking=1.8, key="b")
        a, dy = rise(now, T("c18b", 1.0))
        label(cv, L, 346 + dy, f"A LOSING TRADER AT {E['r140_risk']}", a, WHITE, 6.2, tracking=1.8, key="b")
        label(cv, R, 346 + dy, f"{E['r140_neg_ev']} A TICKET", a, RED, 6.2, anchor="rs", tracking=1.8, key="b")
        unequal(cv, now, "GOOD ODDS ON PAPER", "AN EDGE", T("c17", 1.6), 430.0)


@dataclass
class EndCard:
    key: str = "end"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t0 = T("c19", -0.55)
        background_chart(cv, now, t0 - 11.0, t0 + 6.0, 0.16)
        a, dy = rise(now, t0 + 0.15)
        g = ease_out(ramp(now, t0 + 0.1, 0.6))
        cv.rect(L, 318, L + 2.0, 318 + 62 * g, GREEN, a)
        label(cv, L + 14, 346 + dy, "AURUM", a, WHITE, 22.0, tracking=8.0, key="xb")
        label(cv, L + 15, 366 + dy, "QUANTITATIVE RESEARCH", a, GREY, 7.4, tracking=3.2)
        a2, dy2 = rise(now, t0 + 0.9)
        label(cv, L + 15, 428 + dy2, "RESEARCH  ·  AURUM P909 · P910", a2, WHITE, 8.6, tracking=2.8, key="b")
        label(cv, L + 15, 444 + dy2, "A SIMULATION OF PUBLISHED RULES · NOT A FIRM REVIEW", a2, GREY, 7.4, tracking=2.0)
        label(cv, L + 15, 458 + dy2, "NOT TRADING OR FINANCIAL ADVICE", a2, GREY, 7.4, tracking=2.4)


__all__ = ["Deal", "EndCard", "Hook", "Lottery", "Real", "Risk", "Verdict"]
