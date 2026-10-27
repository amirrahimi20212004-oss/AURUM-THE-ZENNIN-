"""Episode 03's scenes: the scoreboard, the fee trap, the seatbelt, the verdict.

Every keyframe is written against the narration line it illustrates
(`T("c08", 0.4)` = 0.4 s into line c08), so picture and voice stay locked.
Positions are in the series' 576x1024 design space. Components, sizes,
colours and easing are episode 01's (gsv), imported, not copied; the layouts
follow episode 02's grammar (headline, meta, model-bar rows, verdict pairs).
Every bar and dot is a claim from project/evidence.json; the one drawing that
is not data (the seatbelt's market line) says so on screen.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from gsv import chart as ch
from gsv.core import (
    DIM,
    GREEN,
    GREY,
    RED,
    WHITE,
    Canvas,
    clamp,
    ease_in_out,
    ease_out,
    fade_in,
    ramp,
)
from gsv.scenes import L, R, label, rise
from gsv.scenes2 import BAR_FILL, DARK_TRACK, background_chart, fit

from .data import E

HEAD_SIZE = 21.15  # episode 01's headline size
TRACK_X1 = 371.0  # episode 01's model-bar track end
VAL_X = 397.0


def headline(cv: Canvas, now: float, lines: list[tuple[str, float, str]], out: float = 1.0, y: float = 177.0) -> None:
    """Episode 01's two-tone headline: each line rises in."""
    for text, t0, col in lines:
        a, dy = rise(now, t0)
        cv.text(L, y + dy, text, "xb", HEAD_SIZE, col, a * out)
        y += HEAD_SIZE * 1.16


def meta(cv: Canvas, now: float, t0: float, text: str, out: float = 1.0) -> None:
    a, dy = rise(now, t0)
    label(cv, R, 173 + dy, text, a * out, GREY, 5.0, anchor="rs", tracking=1.6)


def out_of(now: float, t0: float, dur: float = 0.45) -> float:
    return 1 - ease_in_out(ramp(now, t0, dur))


def chip(cv: Canvas, x: float, y: float, word: str, col: str, a: float, size: float = 4.6) -> None:
    """A status stamp, right-anchored at x (episode 02's tile chips)."""
    w = cv.measure(word, "b", size, 0.6) + 7
    cv.rect(x - w, y - 7.5, x, y + 3, col, 0.16 * a)
    label(cv, x - 3.5, y, word, a, col, size, anchor="rs", tracking=0.6, key="b")


# =========================================================================================
# 1. The board: three ideas and a random rival, against buying and holding
# =========================================================================================

TILES = [  # (name, what it is)
    ("RANDOM GUESS", "THE RIVAL · PICKS AT RANDOM"),
    ("TREND", "TRACKS THE RECENT AVERAGE"),
    ("MOMENTUM", "BUYS WHAT HAS BEEN RISING"),
    ("CARRY", "CURRENCIES · EARNS THE INTEREST GAP"),
    ("BUY & HOLD", "BUY ONCE, DO NOTHING"),
]
TILE_Y0, TILE_H, TILE_GAP = 262.0, 44.0, 9.0


@dataclass
class Board:
    key: str = "board"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t_stamp = T("c02", 0.35)
        t_dim = T("c03", 0.2)
        dim_all = ease_in_out(ramp(now, t_dim, 0.6))
        for i, (name, sub) in enumerate(TILES):
            y = TILE_Y0 + i * (TILE_H + TILE_GAP)
            a = fade_in(now, T("c01", 0.1) + 0.12 * i, 0.3)
            if a <= 0:
                continue
            lift = (1 - a) * 5
            hold = name == "BUY & HOLD"
            dim = 1 - 0.6 * dim_all
            won = hold and now >= T("c02", 0.9)
            cv.rect(L, y + lift, R, y + TILE_H + lift, "#11151A", 0.9 * a * dim)
            frame = GREEN if won else GREY
            cv.frame_rect(L, y + lift, R, y + TILE_H + lift, frame,
                          (0.35 + (0.6 * ease_out(ramp(now, T("c02", 0.9), 0.4)) if hold else 0)) * a * dim,
                          w=0.9 if won else 0.6)
            label(cv, L + 9, y + 19 + lift, name, a * dim, WHITE, 7.4, tracking=2.0, key="b")
            label(cv, L + 9, y + 32 + lift, sub, a * dim, GREY, 4.6, tracking=1.2)
            if hold:
                ca = fade_in(now, T("c02", 0.9), 0.3)
                if ca > 0:
                    chip(cv, R - 8, y + 26 + lift, "WINNER", GREEN, ca * dim, 5.2)
                    ch.ring(cv, R - 8, y + 9 + lift, now, T("c02", 0.95), GREEN, dim, r=3.2)
            else:
                ca = fade_in(now, t_stamp + 0.12 * i, 0.25)
                if ca > 0:
                    chip(cv, R - 8, y + 26 + lift, "BEATEN", RED, ca * dim, 5.2)
        # the one that held up: not a prediction
        if now >= T("c03", 0.3):
            y = TILE_Y0 + len(TILES) * (TILE_H + TILE_GAP) + 6
            a, dy = rise(now, T("c03", 0.35))
            g = ease_out(ramp(now, T("c03", 0.35), 0.5))
            cv.rect(L, y + dy, R, y + TILE_H + 6 + dy, "#11151A", 0.95 * a)
            cv.frame_rect(L, y + dy, R, y + TILE_H + 6 + dy, GREEN, 0.95 * g * a, w=1.0)
            label(cv, L + 9, y + 21 + dy, "THE SEATBELT", a, GREEN, 8.4, tracking=2.4, key="b")
            label(cv, L + 9, y + 35 + dy, "NOT A PREDICTION · A RISK CONTROL", a, GREY, 4.8, tracking=1.4)
            chip(cv, R - 8, y + 30 + dy, "HELD UP", GREEN, a, 5.6)
            ch.ring(cv, R - 8, y + 11 + dy, now, T("c03", 0.6), GREEN, 1.0, r=3.4)
        out = out_of(now, T("c03", 0.1), 0.5)
        headline(cv, now, [(f"{E['n_ideas']} IDEAS VS THE MARKET.", T("c01"), WHITE),
                           ("ALL BEATEN.", T("c02", 0.1), GREY)], out)
        headline(cv, now, [("ONE THING HELD UP.", T("c03", 0.3), WHITE)], 1.0)
        meta(cv, now, T("c01", 0.3), "BARAR-ZENIN RESEARCH NOTES", out)


# =========================================================================================
# 2. A fair test
# =========================================================================================

CHECKS = [
    ("c04", "REAL MARKET PRICES", f"CRYPTO · {E['crypto_days']} DAYS · {E['crypto_years']}"),
    ("c05", "COSTS CHARGED", f"ON EVERY TRADE · UP TO {E['cost_high']} PER {E['usd_100']}"),
    ("c06", "A RANDOM GUESSER", "EVERY IDEA HAD TO BEAT IT"),
]


@dataclass
class Fair:
    key: str = "fair"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t_in = T.scene_in("fair")
        background_chart(cv, now, t_in - 4.0, t_in + 12.0, 0.18)
        headline(cv, now, [("A FAIR TEST.", t_in + 0.35, WHITE)])
        meta(cv, now, t_in + 0.5, "WALK-FORWARD · PAST DATA")
        for k, (cid, title, sub) in enumerate(CHECKS):
            y = 300.0 + 92 * k
            a, dy = rise(now, T(cid, -0.05))
            if a <= 0:
                continue
            # the box, then a tick drawn in two strokes
            bx, by, s = L + 2, y - 22 + dy, 26.0
            cv.frame_rect(bx, by, bx + s, by + s, GREY, 0.7 * a, w=0.8)
            g1 = ease_out(ramp(now, T(cid, 0.35), 0.18))
            g2 = ease_out(ramp(now, T(cid, 0.53), 0.25))
            p0, p1, p2 = (bx + 6, by + 14), (bx + 11, by + 20), (bx + 21, by + 6)
            if g1 > 0:
                cv.line([p0, (p0[0] + (p1[0] - p0[0]) * g1, p0[1] + (p1[1] - p0[1]) * g1)], GREEN, a, 2.0)
            if g2 > 0:
                cv.line([p1, (p1[0] + (p2[0] - p1[0]) * g2, p1[1] + (p2[1] - p1[1]) * g2)], GREEN, a, 2.0)
            label(cv, L + 44, y - 6 + dy, title, a, WHITE, 9.0, tracking=2.4, key="b")
            label(cv, L + 44, y + 8 + dy, sub, a, GREY, 5.4, tracking=1.6)


# =========================================================================================
# 3. The scoreboard (crypto, at the higher cost)
# =========================================================================================

SCORE_ROWS = [  # (claim, name, line it arrives on, offset)
    ("c_null_hi", "RANDOM GUESS", "c08", 0.25),
    ("c_ewma_hi", "TREND", "c09", 0.15),
    ("c_mom_hi", "MOMENTUM", "c09", 0.55),
    ("c_bh_hi", "BUY & HOLD", "c10", 0.35),
]
ROW_Y = [330.0, 384.0, 438.0, 492.0]


@dataclass
class Scores:
    key: str = "scores"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [("THE SCORE.", T("c07", -0.1), WHITE), ("HIGHER IS BETTER.", T("c07", 0.9), GREY)])
        a, dy = rise(now, T("c07", 0.4))
        label(cv, L, 248 + dy, "WHAT YOU EARN, FOR THE BUMPS YOU SIT THROUGH", a, GREY, 6.0, tracking=1.8, key="b")
        label(cv, L, 260 + dy, "SHARPE RATIO", a, GREY, 5.0, tracking=1.6)
        meta(cv, now, T("c07", 0.2), f"CRYPTO · {E['crypto_years']} · COSTS {E['cost_high']} PER {E['usd_100']}")
        top = E.value("c_bh_hi")
        size = fit(cv, "+0.069R", "xb", 82)  # episode 02's value size
        for (cid, name, line, off), y in zip(SCORE_ROWS, ROW_Y, strict=True):
            t0 = T(line, off)
            a, dy = rise(now, t0 - 0.15)
            if a <= 0:
                continue
            hi = cid == "c_bh_hi"
            label(cv, L, y + dy, name, a, GREEN if hi else WHITE, 7.0, tracking=2.4, key="b" if hi else "sb")
            cv.rect(L, y + 6, TRACK_X1, y + 14, DARK_TRACK, a)
            v = E.value(cid)
            g = ease_in_out(ramp(now, t0, 1.1))
            cv.rect(L, y + 6, L + (TRACK_X1 - L) * v / top * g, y + 14, GREEN if hi else BAR_FILL, a * (0.95 if hi else 0.8))
            txt = E[cid] if g >= 1 else f"{v * g:.2f}"
            cv.text(VAL_X, y + 14 + dy, txt, "xb", size, WHITE if hi else GREY, a)
        # the random guesser's level, carried down through every row
        if now >= T("c08", 1.2):
            x = L + (TRACK_X1 - L) * E.value("c_null_hi") / top
            g = ease_out(ramp(now, T("c08", 1.2), 0.7))
            y0, y1 = ROW_Y[0] - 2, ROW_Y[0] - 2 + (ROW_Y[-1] + 22 - ROW_Y[0]) * g
            yy = y0
            while yy < y1:
                cv.line([(x, yy), (x, min(yy + 4, y1))], WHITE, 0.55, 0.6)
                yy += 7
            a, dy = rise(now, T("c08", 1.4))
            label(cv, x, ROW_Y[-1] + 34 + dy, "GUESSING LEVEL", a, GREY, 4.6, anchor="ms", tracking=1.4)
        # the trend ideas land on it
        if now >= T("c09", 1.5):
            a, dy = rise(now, T("c09", 1.5))
            label(cv, TRACK_X1, ROW_Y[2] + 30 + dy, "TREND IDEAS ≈ GUESSING", a, WHITE, 5.0, anchor="rs", tracking=1.4, key="b")


# =========================================================================================
# 4. The fee trap: momentum at two cost levels
# =========================================================================================


@dataclass
class Fees:
    key: str = "fees"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t_in = T.scene_in("fees")
        a, dy = rise(now, t_in + 0.3)
        label(cv, L, 158 + dy, "MOMENTUM'S SCORE AT TWO COST LEVELS", a, GREY, 5.4, tracking=2.0)
        headline(cv, now, [("THE FEE TRAP.", T("c13", 0.05), WHITE)])
        x0, x1, y0, y1 = L + 60, R - 70, 280.0, 520.0
        vlo, vhi = 0.50, 0.66

        def Y(v: float) -> float:  # noqa: N802
            return y1 - (v - vlo) / (vhi - vlo) * (y1 - y0)

        xa, xb = x0, x1
        ga = fade_in(now, t_in + 0.4, 0.4)
        for x, cid in ((xa, "cost_low"), (xb, "cost_high")):
            cv.line([(x, y0 - 6), (x, y1 + 4)], GREY, 0.35 * ga, 0.6)
            label(cv, x, y1 + 18, f"{E[cid]} PER {E['usd_100']}", ga, WHITE, 6.0, anchor="ms", tracking=1.4, key="b")
        label(cv, (xa + xb) / 2, y1 + 32, "TRADING COSTS", ga, GREY, 4.8, anchor="ms", tracking=1.6)
        # the random guesser at each cost
        gn = ease_out(ramp(now, t_in + 0.6, 0.7))
        n0, n1 = Y(E.value("c_null_lo")), Y(E.value("c_null_hi"))
        cv.line([(xa - 30, n0), (xa - 30 + (xb + 30 - (xa - 30)) * gn, n0 + (n1 - n0) * gn)], WHITE, 0.45 * ga, 0.8)
        label(cv, xb + 30, n1 + 12, "RANDOM GUESS", ga * gn, GREY, 4.6, anchor="rs", tracking=1.2)
        # momentum at the low cost: rises above the line
        if now >= T("c13", 0.2):
            g = ease_out(ramp(now, T("c13", 0.2), 1.0))
            v = E.value("c_null_lo") + (E.value("c_mom_lo") - E.value("c_null_lo")) * g
            yv = Y(v)
            cv.line([(xa, n0), (xa, yv)], GREEN, 0.6, 1.0)
            cv.dot(xa, yv, 3.2, GREEN, 1.0)
            txt = E["c_mom_lo"] if g >= 1 else f"{v:.2f}"
            out1 = 1 - ease_in_out(ramp(now, T("c14", 0.3), 0.4))
            cv.text(xa + 10, yv + 7, txt, "xb", 18.0, WHITE, out1 + (1 - out1) * 0.45)
            a2, dy = rise(now, T("c13", 1.2))
            label(cv, xa + 10, yv + 18 + dy, "ABOVE GUESSING", a2 * out1, GREEN, 5.0, tracking=1.4, key="b")
        # at the higher cost it slides down onto the guessing line
        if now >= T("c14", 0.4):
            g = ease_in_out(ramp(now, T("c14", 0.4), 1.4))
            ya, yb = Y(E.value("c_mom_lo")), Y(E.value("c_mom_hi"))
            xm, ym = xa + (xb - xa) * g, ya + (yb - ya) * g
            cv.line([(xa, ya), (xm, ym)], RED, 0.9, 1.2)
            cv.dot(xm, ym, 3.2, RED if g >= 1 else WHITE, 1.0)
            if g >= 1:
                ch.ring(cv, xb, yb, now, T("c14", 1.85), RED, 1.0, r=5.0)
                a3, dy = rise(now, T("c14", 1.9))
                cv.text(xb - 10, yb - 12 + dy, E["c_mom_hi"], "xb", 18.0, WHITE, a3, anchor="rs")
                label(cv, xb - 10, yb + 24 + dy, "SAME AS GUESSING", a3, RED, 5.4, anchor="rs", tracking=1.4, key="b")
        a, dy = rise(now, T("c15", -0.1))
        cv.text(L, 590 + dy, "NOT AN EDGE.", "xb", HEAD_SIZE, WHITE, a)
        a, dy = rise(now, T("c15", 0.5))
        cv.text(L, 590 + HEAD_SIZE * 1.16 + dy, "A GUESS ABOUT COSTS.", "xb", HEAD_SIZE, GREY, a)


# =========================================================================================
# 5. The seatbelt: an illustration of the mechanism (not market data)
# =========================================================================================


def _belt_path() -> tuple[np.ndarray, np.ndarray]:
    """A made-up market line: calm, wild, calm. Returns prices and the
    volatility the seatbelt reads (a 20-step rolling spread)."""
    rng = np.random.default_rng(303)
    n = 240
    vol = np.where((np.arange(n) > 80) & (np.arange(n) < 160), 2.6, 0.7)
    steps = rng.normal(0.08, 1.0, n) * vol
    price = np.cumsum(steps)
    est = np.array([steps[max(0, i - 20) : i + 1].std() if i else 0.7 for i in range(n)])
    return price, np.maximum(est, 0.5)


BELT_P, BELT_V = _belt_path()


@dataclass
class Belt:
    key: str = "belt"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t_in = T.scene_in("belt")
        n = len(BELT_P)
        x0, x1, y0, y1 = L, R, 262.0, 440.0
        lo, hi = BELT_P.min() - 4, BELT_P.max() + 4

        def X(i: float) -> float:  # noqa: N802
            return x0 + i / (n - 1) * (x1 - x0)

        def Y(v: float) -> float:  # noqa: N802
            return y1 - (v - lo) / (hi - lo) * (y1 - y0)

        a0 = fade_in(now, t_in + 0.1, 0.4)
        label(cv, L, 248, "THE MARKET · CALM, THEN WILD, THEN CALM", a0, GREY, 4.8, tracking=1.4)
        label(cv, R, 248, "ILLUSTRATION · NOT MARKET DATA", a0, GREY, 4.8, anchor="rs", tracking=1.4)
        g = ease_in_out(ramp(now, T("c16", 0.3), T.end("c17", -0.2) - T("c16", 0.3)))
        upto = max(2, int(g * (n - 1)))
        wild = (np.arange(n) > 80) & (np.arange(n) < 160)
        cv.rect(X(81), y0, X(159), y1, RED, 0.06 * fade_in(now, T("c17", 0.0), 0.4))
        pts = [(X(i), Y(float(BELT_P[i]))) for i in range(upto + 1)]
        cv.line(pts, WHITE, 0.9 * a0, 1.0)
        cv.dot(*pts[-1], 1.8, RED if wild[upto] else WHITE, a0)
        # how much we hold: the target over the volatility it reads
        hold = clamp(0.95 / float(BELT_V[upto]), 0.2, 1.0)
        yb = 486.0
        label(cv, L, yb - 10, "HOW MUCH WE HOLD", a0, WHITE, 6.4, tracking=2.0, key="b")
        cv.rect(L, yb, R, yb + 16, DARK_TRACK, a0)
        cv.rect(L, yb, L + (R - L) * hold, yb + 16, RED if wild[upto] else GREEN, 0.85 * a0)
        for cid, off, text, col, xx in (
            ("c17", 0.15, "WILD → HOLD LESS", RED, X(120)),
            ("c17", 2.1, "CALM → HOLD MORE", GREEN, X(205)),
        ):
            a, dy = rise(now, T(cid, off))
            label(cv, xx, y0 + 12 + dy, text, a, col, 5.6, anchor="ms", tracking=1.4, key="b")
        headline(cv, now, [("IT DOESN'T STEER.", T("c18", 0.0), WHITE),
                           ("IT SOFTENS THE CRASH.", T("c18", 1.4), GREY)], y=560.0)
        headline(cv, now, [("THE SEATBELT.", t_in + 0.65, WHITE)])


# =========================================================================================
# 6. The worst fall, with and without it, in two separate periods
# =========================================================================================


@dataclass
class Crash:
    key: str = "crash"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [("THE WORST FALL.", T("c19", -0.2), WHITE)])
        a, dy = rise(now, T("c19", 0.3))
        label(cv, L, 222 + dy, "FROM A PEAK TO THE BOTTOM · CRYPTO · SAME PORTFOLIO", a, GREY, 5.4, tracking=1.6)
        top, depth = 282.0, 300.0  # 0% at top, 100% at top + depth
        panels = [
            ("w1", "FIRST PERIOD", L, ("c19", 0.5), ("c20", 0.1)),
            ("w2", "SECOND PERIOD", 300.0, ("c21", 0.5), ("c21", 1.9)),
        ]
        for k, title, px, t_none, t_vt in panels:
            pa, pdy = rise(now, T(*t_none) - 0.4)
            if pa <= 0:
                continue
            label(cv, px, top - 12 + pdy, f"{title} · {E[k + '_years']}", pa, WHITE, 6.0, tracking=1.8, key="b")
            cv.line([(px, top), (px + 240, top)], GREY, 0.5 * pa, 0.7)
            for j, (cid, name, col, t0) in enumerate((
                (f"{k}_dd_none", "NO SEATBELT", RED, t_none),
                (f"{k}_dd_vt", "SEATBELT", GREEN, t_vt),
            )):
                bx = px + 14 + 118 * j
                ba, bdy = rise(now, T(*t0) - 0.2)
                if ba <= 0:
                    continue
                g = ease_in_out(ramp(now, T(*t0), 1.0))
                v = E.value(cid)
                h = depth * v / 100 * g
                cv.rect(bx, top, bx + 92, top + h, col, 0.85 * ba)
                if g > 0.02:  # the figure counts up with the fall; never a held "0%"
                    txt = E[cid] if g >= 1 else f"{v * g:.0f}%"
                    cv.text(bx + 46, top + h + 26, txt, "xb", 21.0, WHITE, ba, anchor="ms")
                label(cv, bx + 46, top + h + 38, name, ba, col, 4.8, anchor="ms", tracking=1.4, key="b")
        if now >= T("c22", 0.1):
            a, dy = rise(now, T("c22", 0.1))
            ch.ring(cv, L + 8, 628 + dy, now, T("c22", 0.2), GREEN, 1.0, r=3.4)
            label(cv, L + 20, 631 + dy, "SAME RESULT, IN BOTH PERIODS", a, GREEN, 6.4, tracking=1.8, key="b")


# =========================================================================================
# 7. The score check: the second period reverses it
# =========================================================================================


@dataclass
class Check:
    key: str = "check"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [("DID IT RAISE", T("c23", -0.3), WHITE), ("THE SCORE?", T("c23", 0.0), GREY)])
        lo, hi = 0.30, 0.62
        rows = [("w1", "FIRST PERIOD", "c23", 0.4, GREEN), ("w2", "SECOND PERIOD", "c24", 0.3, RED)]
        for j, (k, title, line, off, col) in enumerate(rows):
            y = 300.0 + 150 * j
            a, dy = rise(now, T(line, off - 0.3))
            if a <= 0:
                continue
            label(cv, L, y + dy, f"{title} · {E[k + '_years']}", a, WHITE, 6.4, tracking=1.8, key="b")
            xa, xb = L + 40, R - 110

            def Y(v: float, y=y) -> float:  # noqa: N802
                return y + 100 - (v - lo) / (hi - lo) * 90

            va, vb = E.value(k + "_s_none"), E.value(k + "_s_vt")
            label(cv, xa, y + 122 + dy, "WITHOUT", a, GREY, 4.6, anchor="ms", tracking=1.4)
            label(cv, xb, y + 122 + dy, "WITH THE SEATBELT", a, GREY, 4.6, anchor="ms", tracking=1.4)
            cv.dot(xa, Y(va), 3.0, WHITE, a)
            cv.text(xa - 10, Y(va) + 6, E[k + "_s_none"], "xb", 12.0, WHITE, a, anchor="rs")
            g = ease_in_out(ramp(now, T(line, off), 0.9))
            if g > 0:
                xm, ym = xa + (xb - xa) * g, Y(va) + (Y(vb) - Y(va)) * g
                cv.line([(xa, Y(va)), (xm, ym)], col, 0.95, 1.4)
                cv.dot(xm, ym, 3.0, col, 1.0)
            if g >= 1:
                a2, dy2 = rise(now, T(line, off + 0.9))
                cv.text(xb + 10, Y(vb) + 6 + dy2, E[k + "_s_vt"], "xb", 12.0, WHITE, a2)
                label(cv, xb + 10, Y(vb) + 18 + dy2, "UP" if col == GREEN else "DOWN · REVERSED", a2, col, 5.0, tracking=1.4, key="b")
        a, dy = rise(now, T("c25", 0.0))
        tsize = fit(cv, "HIGH RECLAIM RATE", "b", 248, 3.2)
        label(cv, L, 600 + dy, "ONE TEST", a, WHITE, tsize, tracking=3.2, key="b")
        a, dy = rise(now, T("c25", 0.35))
        cv.text(L + 150, 604 + dy, "≠", "xb", 24.0, GREEN, a)
        a, dy = rise(now, T("c25", 0.7))
        label(cv, L + 190, 600 + dy, "PROOF", a, WHITE, tsize, tracking=3.2, key="b")


# =========================================================================================
# 8. Verdict, in the series' grammar; then the end card
# =========================================================================================


@dataclass
class Verdict:
    key: str = "verdict"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t_in = T.scene_in("verdict")
        background_chart(cv, now, t_in - 4.0, t_in + 12.0, 0.20)
        a, dy = rise(now, t_in + 0.6)
        label(cv, L, 160 + dy, "BARAR-ZENIN · CRYPTO AND CURRENCIES · PAST DATA", a, GREY, 5.4, tracking=2.0)
        q = fit(cv, "BEAT THE MARKET?", "xb", 300)
        for text, ans, col, line, y in (
            ("BEAT THE MARKET?", "NO.", RED, "c26", 230.0),
            ("FALL LESS?", "YES.", GREEN, "c27", 268.0),
        ):
            a, dy = rise(now, T(line, -0.05))
            cv.text(L, y + dy, text, "xb", q, GREY, a)
            a, dy = rise(now, T(line, 1.0))
            cv.text(R, y + dy, ans, "xb", q, col, a, anchor="rs")
        a, dy = rise(now, T("c28", -0.2))
        cv.line([(L, 300), (R, 300)], GREY, 0.18 * a, 0.5)
        for k, (what, state, col, off) in enumerate((
            ("BOOSTS RETURNS", "NO", RED, 0.0),
            ("SMALLER WORST FALLS", "YES · BOTH PERIODS", GREEN, 1.3),
            ("IN CALM TIMES IT HOLDS MORE", "SHOCKS STILL HURT", GREY, 2.2),
        )):
            a, dy = rise(now, T("c28", off))
            y = 332 + 28 * k
            label(cv, L, y + dy, what, a, WHITE, 6.2, tracking=2.0, key="b")
            label(cv, R, y + dy, state, a, col, 6.2, anchor="rs", tracking=2.0, key="b")
        cv.line([(L, 430), (R, 430)], GREY, 0.18 * fade_in(now, T("c26", 0.0), 0.3), 0.5)
        tsize = fit(cv, "HIGH RECLAIM RATE", "b", 248, 3.2)
        a, dy = rise(now, T("c26", 0.3))
        label(cv, L, 470 + dy, "PREDICTING", a, WHITE, tsize, tracking=3.2, key="b")
        a, dy = rise(now, T("c26", 0.7))
        cv.text(L + 1, 514 + dy, "≠", "xb", 24.0, GREEN, a)
        a, dy = rise(now, T("c27", 0.3))
        label(cv, L, 542 + dy, "PROTECTING", a, WHITE, tsize, tracking=3.2, key="b")


@dataclass
class EndCard:
    key: str = "end"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t0 = T("c30", -0.55)
        background_chart(cv, now, t0 - 11.0, t0 + 6.0, 0.16)
        a, dy = rise(now, t0 + 0.15)
        g = ease_out(ramp(now, t0 + 0.1, 0.6))
        cv.rect(L, 318, L + 2.0, 318 + 62 * g, GREEN, a)
        label(cv, L + 14, 346 + dy, "AURUM", a, WHITE, 22.0, tracking=8.0, key="xb")
        label(cv, L + 15, 366 + dy, "QUANTITATIVE RESEARCH", a, GREY, 7.4, tracking=3.2)
        a2, dy2 = rise(now, t0 + 0.9)
        label(cv, L + 15, 428 + dy2, "RESEARCH  ·  BARAR-ZENIN", a2, WHITE, 8.6, tracking=2.8, key="b")
        label(cv, L + 15, 444 + dy2, "STATUS: NO WAY TO BEAT THE MARKET FOUND", a2, GREY, 7.4, tracking=2.4)
        label(cv, L + 15, 458 + dy2, "NOT TRADING ADVICE · PAST DATA, COSTS ASSUMED", a2, GREY, 7.4, tracking=2.4)


__all__ = ["DIM", "Belt", "Board", "Check", "Crash", "EndCard", "Fair", "Fees", "Scores", "Verdict"]
