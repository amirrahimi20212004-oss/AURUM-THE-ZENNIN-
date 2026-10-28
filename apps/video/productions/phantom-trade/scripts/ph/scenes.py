"""Episode 07's scenes: the crash, the hole in the data, the copied price.

Every keyframe is written against the narration line it illustrates. Every
figure is a claim from project/evidence.json (Aurum P911's worst trade and
P912's investigation of it). The price line joins the recorded minute prices
of that morning with straight lines (the minutes between them are not drawn
from data) and says so; the dot field and the long background line are
illustrations and say so. Components and easing are episode 01's (gsv), the
motion is the upgrade's (gsv/fx).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from gsv.core import GREEN, GREY, RED, WHITE, Canvas, ease_in_out, ease_out, fade_in, ramp
from gsv.fx import kinetic, spark
from gsv.scenes import L, R, label, rise
from gsv.scenes2 import DARK_TRACK, background_chart, fit

from .data import E, series

HEAD_SIZE = 26.0

# --- the morning, minute by minute ---------------------------------------------------------
# minute 0 is the open; minutes 5-10 are the copied ones; minute 11 is the first real bar after.
BARS = series("defect_bars")
REAL_A = [(0, BARS["bar0"]["prices"][0]), (1, BARS["bar0"]["prices"][3]), (5, BARS["bar1_4"]["prices"][2])]
FLAT = [(5, BARS["filled"]["prices"][0]), (11, BARS["filled"]["prices"][0])]
JUMP = [(11, BARS["bar11"]["prices"][0]), (12, BARS["bar11"]["prices"][3])]
COPIED = range(5, 11)
ENTRY_MIN = 7.0  # where the entry marker sits on the copied line (illustration: any copied minute)

X0, X1 = L + 6, R - 70
Y_LO, Y_HI = 1822.0, 1884.0
YB, YT = 520.0, 300.0


def px(m: float) -> float:
    return X0 + (X1 - X0) * m / 12.0


def py(p: float) -> float:
    return YB - (YB - YT) * (p - Y_LO) / (Y_HI - Y_LO)


def headline(cv: Canvas, now: float, lines: list[tuple[str, float, str]], y: float = 177.0, size: float = HEAD_SIZE) -> None:
    for text, t0, col in lines:
        kinetic(cv, now, L, y, text, t0, size, col, GREEN if col != RED else WHITE)
        y += size * 1.16


def meta(cv: Canvas, now: float, t0: float, text: str, y: float = 173.0) -> None:
    a, dy = rise(now, t0)
    label(cv, R, y + dy, text, a, GREY, 5.0, anchor="rs", tracking=1.6)


def tag(cv: Canvas, x: float, y: float, word: str, col: str, a: float, size: float = 6.4, anchor: str = "ls") -> None:
    """Episode 05's chip: a solid bar and white text."""
    w = cv.measure(word, "b", size, 1.2) if anchor == "rs" else 0.0
    x = x - w - 8 if anchor == "rs" else x
    cv.rect(x, y - size * 1.3, x + 3, y + size * 0.45, col, a)
    label(cv, x + 8, y, word, a, WHITE, size, tracking=1.2, key="b")


def partial(pts: list[tuple[float, float]], g: float) -> list[tuple[float, float]]:
    """The first fraction g of a polyline (by x)."""
    if g >= 1:
        return pts
    xe = pts[0][0] + (pts[-1][0] - pts[0][0]) * g
    out = [pts[0]]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:], strict=False):
        if xb <= xe:
            out.append((xb, yb))
        else:
            u = (xe - xa) / max(1e-9, xb - xa)
            out.append((xe, ya + (yb - ya) * u))
            break
    return out


def dashed(cv: Canvas, x0: float, x1: float, y: float, col: str, a: float, w: float, now: float) -> None:
    step, on = 9.0, 5.0
    off = (now * 14.0) % step  # the dashes crawl: the copied line is never still
    x = x0 - off
    while x < x1:
        a0, a1 = max(x0, x), min(x1, x + on)
        if a1 > a0:
            cv.line([(a0, y), (a1, y)], col, a, w)
        x += step


def axis(cv: Canvas, a: float) -> None:
    cv.line([(X0, YB + 12), (X1, YB + 12)], GREY, 0.5 * a, 0.6)
    label(cv, X0, YB + 26, "THE OPEN", a, GREY, 4.8, tracking=1.2)
    label(cv, X1, YB + 26, "ONE MINUTE PER STEP", a, GREY, 4.8, anchor="rs", tracking=1.2)
    label(cv, X0, YT - 16, "STRAIGHT LINES JOIN THE RECORDED PRICES · ILLUSTRATION", a, GREY, 4.6, tracking=1.2)


def price_tag(cv: Canvas, m: float, cid: str, col: str, a: float, dy: float = 0.0) -> None:
    y = py(E.value(cid)) + dy
    cv.line([(px(m) + 6, y), (X1 + 8, y)], col, 0.35 * a, 0.5)
    cv.text(R, y + 3.5, E[cid], "xb", 9.0, col, a, anchor="rs")


# =========================================================================================


@dataclass
class Hook:
    key: str = "hook"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        background_chart(cv, now, -4.0, 12.0, 0.22)
        big = fit(cv, "OUR WORST TRADE", "xb", 490)
        kinetic(cv, now, L, 280, "OUR WORST TRADE", 0.15, big, WHITE, RED, per_word=0.16)
        kinetic(cv, now, L, 280 + big * 1.15, "NEVER HAPPENED.", T("c01", 1.0), big, GREEN, WHITE, per_word=0.2)
        # a red bar sweeps under WORST, then holds and breathes
        g = ease_in_out(ramp(now, T("c02", 0.0), 0.6))
        if g > 0:
            x0 = L + cv.measure("OUR ", "xb", big)
            x1 = x0 + cv.measure("WORST", "xb", big)
            hold = 0.85 + 0.15 * np.sin(4.0 * now)
            cv.rect(x0, 290, x0 + (x1 - x0) * g, 296, RED, hold)
            spark(cv, x0 + (x1 - x0) * g, 293, 1 - ramp(now, T("c02", 0.6), 0.4), now)
        a, dy = rise(now, T("c02", 0.5))
        label(cv, L, 420 + dy, f"AURUM P911 · A TEST ON {E['defect_inst']} · P912 FOUND WHY", a, GREY, 6.0, tracking=1.6, key="b")


@dataclass
class Crash:
    key: str = "crash"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        tag(cv, L, 168, E["date_text"], RED, rise(now, T("c03", -0.1))[0], 9.0)
        a, dy = rise(now, T("c03", 0.8))
        label(cv, L, 196 + dy, f"{E['defect_inst']} · THE NEW YORK OPEN", a, GREY, 7.0, tracking=2.0, key="b")
        a0 = fade_in(now, T("c03", 0.4), 0.4)
        axis(cv, a0)
        # what the backtest saw: the fall, a flat stretch, a jump. Nothing marked yet.
        g = ease_in_out(ramp(now, T("c03", 0.6), 2.6))
        line = [(px(m), py(p)) for m, p in REAL_A + FLAT[1:]]
        seen = partial(line, g)
        cv.line(seen, WHITE, 0.95, 1.4)
        if 0 < g < 1:
            spark(cv, *seen[-1], 1.0, now)
        price_tag(cv, 0, "open_px", GREY, fade_in(now, T("c03", 0.8), 0.4))
        # the sell
        a, dy = rise(now, T("c03b", 1.6))
        if a > 0:
            x, y = px(ENTRY_MIN), py(E.value("filled_px"))
            cv.dot(x, y, 4.0 + 1.0 * np.sin(6 * now), RED, a)
            tag(cv, x - 4, y + 22 + dy, "SELL", RED, a, 7.0)
        gj = ease_out(ramp(now, T("c04", 0.2), 0.5))
        if gj > 0:
            p0 = (px(11), py(E.value("filled_px")))
            p1 = (px(11), py(E.value("filled_px")) + (py(E.value("next_open")) - py(E.value("filled_px"))) * gj)
            cv.line([p0, p1], WHITE, 0.95, 1.4)
            cv.line([p1, (px(11) + (px(12) - px(11)) * gj, py(JUMP[1][1]) * gj + p1[1] * (1 - gj))], WHITE, 0.95, 1.4)
            spark(cv, *p1, 1 - ramp(now, T("c04", 0.8), 0.5), now, 1.3)
        # the loss counts up
        gl = ease_out(ramp(now, T("c04", 1.0), 1.8))
        if gl > 0:
            v = abs(E.value("loss_usd"))
            txt = E["loss_usd"] if gl >= 1 else f"−${int(v * gl):,}"
            cv.text(L, 612, txt, "xb", 40.0, RED, fade_in(now, T("c04", 1.0), 0.2), tracking=-0.6)
            a, dy = rise(now, T("c04", 2.6))
            label(cv, L, 632 + dy, f"ON A {E['stake_usd']} RISK · {E['defect_r']}", a, WHITE, 6.6, tracking=1.6, key="b")
        a, dy = rise(now, T("c05", 0.1))
        tag(cv, R, 612 + dy, "WORST TRADE IN THE TEST", RED, a, 7.0, anchor="rs")


@dataclass
class Hole:
    key: str = "hole"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [(f"{E['defect_minutes']} MINUTES", T("c06", -0.1), WHITE), ("MISSING.", T("c06", 0.5), RED)])
        meta(cv, now, T("c06", 0.6), "THE SAME MORNING, LOOKED AT CLOSELY")
        # minute slots: real ones solid green, missing ones empty and pulsing, then stamped
        sw = (X1 - X0) / 13
        ys = 262.0
        for m in range(13):
            x0, x1 = X0 + sw * m + 2, X0 + sw * (m + 1) - 2
            a, dy = rise(now, T("c06", 0.2 + 0.05 * m))
            if m in COPIED:
                stamp = ease_out(ramp(now, T("c07", 1.0 + 0.28 * (m - 5)), 0.3))
                pulse = 0.55 + 0.45 * np.sin(5.0 * now - m)
                cv.frame_rect(x0, ys + dy, x1, ys + 16 + dy, RED, a * (pulse if stamp < 1 else 1.0), w=0.8)
                if stamp > 0:
                    cv.rect(x0, ys + dy + 16 * (1 - stamp), x1, ys + 16 + dy, RED, 0.9 * a)
                    if stamp < 1:
                        spark(cv, (x0 + x1) / 2, ys + dy + 16 * (1 - stamp), 1.0, now, 0.8)
            else:
                cv.rect(x0, ys + dy, x1, ys + 16 + dy, GREEN, 0.9 * a)
        a = fade_in(now, T("c06", 1.0), 0.3)
        label(cv, X0, ys + 30, "REAL", a, GREEN, 5.6, tracking=1.4, key="b")
        label(cv, X0 + sw * 5 + 2, ys + 30, "NO PRICES", a * (1 - fade_in(now, T("c07", 1.0), 0.3)), RED, 5.6, tracking=1.4, key="b")
        label(cv, X0 + sw * 5 + 2, ys + 30, "COPIED", fade_in(now, T("c07", 1.0), 0.3), RED, 5.6, tracking=1.4, key="b")
        # the chart again, now with the parts named
        a0 = fade_in(now, T("c06", 0.6), 0.4)
        axis(cv, a0)
        real = [(px(m), py(p)) for m, p in REAL_A]
        cv.line(real, GREEN, 0.95 * a0, 1.4)
        price_tag(cv, 0, "open_px", GREY, a0)
        gf = ease_in_out(ramp(now, T("c07b", 0.0), 1.4))
        yf = py(E.value("filled_px"))
        if gf > 0:
            dashed(cv, px(5), px(5) + (px(11) - px(5)) * gf, yf, RED, 0.95, 1.6, now)
            if gf < 1:
                spark(cv, px(5) + (px(11) - px(5)) * gf, yf, 1.0, now)
            a, dy = rise(now, T("c07b", 1.4))
            label(cv, px(8), yf + 18 + dy, "A FLAT LINE · THE SAME PRICE, COPIED", a, RED, 5.6, anchor="ms", tracking=1.2, key="b")
        # the entry, on a price nobody traded at
        a, dy = rise(now, T("c08", 0.8))
        if a > 0:
            x = px(ENTRY_MIN)
            r = 4.0 + 2.5 * ease_out(ramp(now, T("c08", 0.8), 0.5))
            cv.ring(x, yf, r + 3 * np.sin(5 * now) ** 2, WHITE, a, 0.8)
            cv.dot(x, yf, 3.0, WHITE, a)
            price_tag(cv, ENTRY_MIN, "filled_px", RED, a)
            tag(cv, x - 4, yf + 40 + dy, "OUR SELL", RED, a, 7.0)
        a, dy = rise(now, T("c08b", 0.4))
        tag(cv, L, 600 + dy, "NO REAL TRADE AT THIS PRICE", RED, a, 8.0)
        # the jump when real prices come back
        gj = ease_out(ramp(now, T("c09", 0.6), 0.6))
        if gj > 0:
            yn = py(E.value("next_open"))
            yy = yf + (yn - yf) * gj
            cv.line([(px(11), yf), (px(11), yy)], GREEN, 0.95, 1.6)
            if gj >= 1:
                cv.line([(px(11), yn), (px(12), py(JUMP[1][1]))], GREEN, 0.95, 1.4)
            spark(cv, px(11), yy, 1 - ramp(now, T("c09", 1.4), 0.6), now, 1.5)
            price_tag(cv, 11, "next_open", GREEN, fade_in(now, T("c09", 1.0), 0.3))
            a, dy = rise(now, T("c09", 1.6))
            tag(cv, L, 632 + dy, f"+{E['gap_pts']} POINTS WHEN REAL PRICES CAME BACK", GREEN, a, 7.0)


@dataclass
class Lesson:
    key: str = "lesson"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        headline(cv, now, [("A FAKE PRICE", T("c10", -0.1), WHITE), ("MADE A FAKE LOSS.", T("c10", 0.4), RED)])
        # the others: one dot per trade
        n = E.value("path_trades")
        g = ease_out(ramp(now, T("c11", 1.4), 2.0))
        k = int(n * g)
        if g > 0:
            cv.text(L, 300, E["path_trades"] if g >= 1 else str(k), "xb", 40.0, WHITE, fade_in(now, T("c11", 1.4), 0.2), tracking=-0.6)
            a, dy = rise(now, T("c11", 2.4))
            label(cv, L, 320 + dy, "MORE TRADES HELD ACROSS COPIED MINUTES", a, WHITE, 6.4, tracking=1.6, key="b")
            label(cv, R, 336, "ONE DOT PER TRADE · LAYOUT IS AN ILLUSTRATION", fade_in(now, T("c11", 2.0), 0.4), GREY, 4.6, anchor="rs", tracking=1.2)
            cols = 40
            for i in range(k):
                r, c = divmod(i, cols)
                x, y = L + 4 + c * 11.2, 352 + r * 10.0
                tw = 0.6 + 0.4 * np.sin(3.0 * now - 0.3 * c - 0.5 * r)
                cv.dot(x, y, 2.2, RED, tw)
        # copied prices hide in plain sight: a long line with flat stretches that glint
        a0 = fade_in(now, T("c11b", 0.0), 0.5)
        if a0 > 0:
            rng = np.random.default_rng(7)
            steps = rng.normal(0, 3.2, 140)
            flats = [(18, 25), (52, 56), (88, 96), (117, 121)]
            for s, e in flats:
                steps[s:e] = 0.0
            y = 560 + np.cumsum(steps) * 0.6
            y = y - y.mean() + 560
            xs = np.linspace(L, R, len(y))
            g2 = ease_in_out(ramp(now, T("c11b", 0.0), 1.4))
            m = max(2, int(len(y) * g2))
            cv.line(list(zip(xs[:m], y[:m], strict=True)), GREY, 0.8 * a0, 1.0)
            for j, (s, e) in enumerate(flats):
                if e < m:
                    ga = fade_in(now, T("c11b", 1.2 + 0.3 * j), 0.3)
                    cv.line([(xs[s], y[s]), (xs[e], y[e])], RED, ga, 1.8)
                    spark(cv, (xs[s] + xs[e]) / 2, y[s], ga * (0.6 + 0.4 * np.sin(4 * now + j)), now, 0.8)
            label(cv, L, 606, "FLAT STRETCHES LOOK LIKE A CALM MARKET · ILLUSTRATION", a0, GREY, 4.8, tracking=1.2)


@dataclass
class Verdict:
    key: str = "verdict"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t_in = T.scene_in("verdict")
        background_chart(cv, now, t_in - 4.0, t_in + 12.0, 0.20)
        a, dy = rise(now, t_in + 0.3)
        label(cv, L, 168 + dy, "THE LESSON FOR ANY QUANT", a, GREY, 6.0, tracking=2.0, key="b")
        size = fit(cv, "THAT NEVER HAPPENED.", "xb", 490)
        y = 240.0
        kinetic(cv, now, L, y, "BEFORE YOU TRUST", T("c12", 1.6), size, WHITE, GREEN)
        kinetic(cv, now, L, y + size * 1.15, "A BACKTEST,", T("c12", 2.2), size, WHITE, GREEN)
        kinetic(cv, now, L, y + size * 2.6, "FIND THE PRICES", T("c13", 0.0), size, GREEN, WHITE)
        kinetic(cv, now, L, y + size * 3.75, "THAT NEVER HAPPENED.", T("c13", 0.6), size, GREEN, WHITE)
        a, dy = rise(now, T("c13b", 0.2))
        tag(cv, L, 520 + dy, "COUNT THE COPIED MINUTES", RED, a, 8.0)
        a, dy = rise(now, T("c13b", 1.2))
        tag(cv, L, 550 + dy, "THEN TEST WITHOUT THEM", GREEN, a, 8.0)
        w = fade_in(now, T("c13b", 1.8), 0.4)
        cv.rect(L, 576, L + (R - L) * ease_in_out(ramp(now, T("c13b", 1.8), 1.2)), 578, DARK_TRACK, w)


@dataclass
class EndCard:
    key: str = "end"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t0 = T("c14", -0.55)
        background_chart(cv, now, t0 - 11.0, t0 + 6.0, 0.16)
        a, dy = rise(now, t0 + 0.15)
        g = ease_out(ramp(now, t0 + 0.1, 0.6))
        cv.rect(L, 318, L + 2.0, 318 + 62 * g, GREEN, a)
        label(cv, L + 14, 346 + dy, "AURUM", a, WHITE, 22.0, tracking=8.0, key="xb")
        label(cv, L + 15, 366 + dy, "QUANTITATIVE RESEARCH", a, GREY, 7.4, tracking=3.2)
        a2, dy2 = rise(now, t0 + 0.9)
        label(cv, L + 15, 428 + dy2, "RESEARCH  ·  AURUM P911 · P912", a2, WHITE, 8.6, tracking=2.8, key="b")
        label(cv, L + 15, 444 + dy2, "CHECK YOUR GAPS", a2, GREEN, 7.4, tracking=2.4, key="b")
        label(cv, L + 15, 458 + dy2, "NOT TRADING OR FINANCIAL ADVICE", a2, GREY, 7.4, tracking=2.4)


__all__ = ["Crash", "EndCard", "Hole", "Hook", "Lesson", "Verdict"]
