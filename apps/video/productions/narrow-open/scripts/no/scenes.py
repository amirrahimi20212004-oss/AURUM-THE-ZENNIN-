"""Episode 10's world: one continuous stage the camera travels through.

Zones, in world units (design px at zoom 1):

    C  the narrow day's chart        x 20-556,   y 300-880   (the hook, the rule, the target)
    S  the suspects board            x 20-556,   y 980-1400  (53 conditions, four named)
    Q  the concentration board       x 640-1176, y 980-1400  (target-hit rate by box width)
    W  the wide day's chart          x 640-1176, y -560-880  (the same rule, a wide box)
    F  the fees board                x 20-556,   y 1540-1960 (cost as a share of the risk)

The two charts are drawings that explain the rule and say so (the overlay's
illustration label is up whenever they are). Every bar on Q and F is drawn
from a claim in project/evidence.json; the only figures shown are claims.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from gsv.core import ease_out, ramp
from gsv.stage import (
    AMBER, CYAN, INK, MINT, ROSE, SLATE, View, candle, chip, dashed, focus_ring, grid, level,
    sparks, specks, tag, time_box, triangle,
)

from .data import E

# --- the narrow day (zone C) ---------------------------------------------------------------
STEP, CW = 20.0, 12.0  # candle spacing and body width
X0 = 30.0  # candle 0
OPEN_I = 3  # the opening candle
BOX_TOP, BOX_BOT = 760.0, 800.0  # the narrow box: risk 40
ENTRY = BOX_TOP
RISK = BOX_BOT - BOX_TOP
TARGET = ENTRY - 10 * RISK  # 360: the rule's ten times (claim target_x)
HIT_I = 22
N_C = 26
AXIS_X = 548.0


def _day(seed: int, n: int, open_i: int, top: float, bot: float, peak_i: int, peak: float, reach: bool) -> list[tuple[float, float, float, float]]:
    """A drawn day: three quiet candles, the opening candle filling the box, then a
    climb toward `peak` by candle `peak_i` with pullbacks. Drawn, not data."""
    rng = np.random.default_rng(seed)
    out = []
    c = (top + bot) / 2 + 6
    for i in range(open_i):
        o = c
        c = o + rng.normal(0, 4)
        out.append((o, min(o, c) - abs(rng.normal(0, 3)), max(o, c) + abs(rng.normal(0, 3)), c))
    out.append((bot - 4, top, bot, top + 4))  # the opening candle spans the box, closes up
    c = top + 4
    for i in range(open_i + 1, n):
        u = (i - open_i) / (peak_i - open_i)
        goal = top + (peak - top) * min(1.0, u ** 0.9)
        o = c
        c = goal + rng.normal(0, 9) if i < peak_i else (peak + 18 + rng.normal(0, 6) if i > peak_i else peak + 10)
        h = min(o, c) - abs(rng.normal(0, 6))
        if i == peak_i and reach:
            h = peak
        h = max(h, peak) if (i != peak_i or not reach) and h < peak else h
        lo = max(o, c) + abs(rng.normal(0, 5))
        out.append((o, h, lo, c))
    return out


DAY_C = _day(7, N_C, OPEN_I, BOX_TOP, BOX_BOT, HIT_I, TARGET, True)

# --- the wide day (zone W) -------------------------------------------------------------------
WX0 = 650.0
W_TOP, W_BOT = 680.0, 800.0  # the wide box: risk 120
W_TARGET = W_TOP - 10 * (W_BOT - W_TOP)  # -520
DAY_W = _day(19, N_C, OPEN_I, W_TOP, W_BOT, 24, W_TOP - 380, False)

QX = [700.0 + k * 100 for k in range(5)]  # zone Q bar centres
QBASE = 1330.0
SX0, SY0 = 52.0, 1060.0  # zone S card grid origin


def cx(i: int, x0: float = X0) -> float:
    return x0 + i * STEP


def chart(v: View, now: float, day, x0: float, n_show: float, top: float, bot: float, a: float = 1.0, box_a: float = 1.0) -> None:
    """Candles up to `n_show` (fractional: the last one grows), the box, volume."""
    n = int(n_show)
    for i, (o, h, lo, c) in enumerate(day[: n + 1]):
        g = 1.0 if i < n else n_show - n
        if g <= 0:
            continue
        cc = o + (c - o) * g
        hh = o + (h - o) * g if h < o else h
        candle(v, cx(i, x0), o, min(hh, cc, o), max(lo, cc, o), cc, CW, a * (0.55 if i < OPEN_I else 1.0))
        vh = 10 + 26 * abs(math.sin(i * 1.7 + x0)) + (24 if i == OPEN_I else 0)
        v.rect(cx(i, x0) - CW / 2, 880 - vh, cx(i, x0) + CW / 2, 880, CYAN if i == OPEN_I else "#2A3A5A", a * (0.9 if i == OPEN_I else 0.7))
    if box_a > 0:
        xb = cx(OPEN_I, x0) - CW
        v.rect(xb, top, x0 + 516, bot, CYAN, 0.08 * box_a)
        v.frame_rect(xb, top, x0 + 516, bot, CYAN, 0.9 * box_a, w=1.4)


def ruler(v: View, x: float, y0: float, step: float, now: float, t0: float, dur: float, col: str = AMBER, w: float = 1.4) -> float:
    """Ten risk lengths stacked up from the entry, drawn as they climb. Returns
    the fraction drawn."""
    g = ramp(now, t0, dur)
    if g <= 0:
        return 0.0
    top = y0 - 10 * step * g
    dashed(v, x, y0, x, top, col, 0.9, w, phase=now * 18)
    for k in range(1, 11):
        yk = y0 - k * step
        if yk >= top - 0.5:
            v.line([(x - 7, yk), (x + 7, yk)], col, 0.95, w)
    return g


# =========================================================================================


@dataclass
class World:
    key: str = "stage"

    def draw(self, v: View, now: float, T) -> None:  # noqa: N803
        grid(v, -900, -1400, 2100, 2600)
        specks(v, now, -600, -900, 1800, 2400)
        self.zone_c(v, now, T)
        self.zone_s(v, now, T)
        self.zone_q(v, now, T)
        self.zone_w(v, now, T)
        self.zone_f(v, now, T)

    # --- C: the narrow day ---------------------------------------------------------------
    def candles_shown(self, now: float, T) -> float:  # noqa: N803
        if now < T("c02", 0.0):
            return N_C - 1.0
        if now < T("c19", 0.0):
            back = ramp(now, T("c02", 0.0), 0.5)  # rewind to the open
            n = (N_C - 1) - (N_C - 1 - OPEN_I) * ease_out(back)
            n = n if back < 1 else OPEN_I + 0.999 * ramp(now, T("c02", 1.6), 0.5)
            n += 4.0 * ramp(now, T("c04", 0.2), 1.3)  # the breakout
            n += (HIT_I - OPEN_I - 4) * ramp(now, T("c06", 0.9), 1.5)  # the climb, as the camera follows
            n += (N_C - 1 - HIT_I) * ramp(now, T("c07", 0.4), 1.0)
            return min(N_C - 1.0, n)
        return N_C - 1.0

    def zone_c(self, v: View, now: float, T) -> None:  # noqa: N803
        if not v.visible(0, 250, 580, 900):
            return
        n = self.candles_shown(now, T)
        box_a = 1.0 if (now < T("c02", 0.0) or now >= T("c03", 0.0)) else 0.0
        if T("c03", 0.0) <= now < T("c03", 0.6):
            box_a = ease_out(ramp(now, T("c03", 0.0), 0.6))
        narrow = now >= T("c11", 0.6) and now < T("c12", 0.0)
        chart(v, now, DAY_C, X0, n, BOX_TOP, BOX_BOT, 1.0, box_a)
        if narrow:  # the box, lit: the one thing that mattered
            xb = cx(OPEN_I) - CW
            pulse = 0.6 + 0.4 * math.sin(10 * now)
            v.frame_rect(xb, BOX_TOP, X0 + 516, BOX_BOT, MINT, pulse, w=2.6)
            focus_ring(v, cx(OPEN_I), (BOX_TOP + BOX_BOT) / 2, now, T("c11", 0.7), MINT, 10, 90, 0.8)
            chip(v, cx(OPEN_I) + 70, BOX_TOP - 34, "THE BOX", "NARROW", MINT, now, T("c11", 1.0), 10)
        # the open, marked
        if T("c02", 1.0) <= now < T("c06", 0.0):
            time_box(v, cx(OPEN_I), BOX_TOP - 46, E["open_start"], now, T("c02", 1.0), 13)
            focus_ring(v, cx(OPEN_I), (BOX_TOP + BOX_BOT) / 2, now, T("c02", 1.3), CYAN, 8, 60, 0.7)
        # the axis tags
        last = DAY_C[min(int(n), N_C - 1)][3]
        tag(v, AXIS_X, last, "LIVE", MINT, 1.0, 8, anchor="r")
        if now >= T("c04", 0.0) or now < T("c02", 0.0):
            level(v, X0, AXIS_X - 40, ENTRY, MINT, 0.5, 1.0, glow=False)
        if now >= T("c05", 0.0) or now < T("c02", 0.0):
            g = ease_out(ramp(now, T("c05", 0.0), 0.4)) if now >= T("c02", 0.0) else 1.0
            level(v, X0, X0 + (AXIS_X - X0) * g, BOX_BOT, ROSE, 0.95, 1.8)
            tag(v, AXIS_X, BOX_BOT + 12, "STOP", ROSE, g, 8, anchor="r")
        # the breakout buyer
        if now >= T("c04", 0.8) and now < T("c19", 0.0):
            g = ease_out(ramp(now, T("c04", 0.8), 0.3))
            triangle(v, cx(OPEN_I + 1), BOX_TOP - 18 - 6 * g, 6, MINT, g)
            v.text(cx(OPEN_I + 1) + 12, BOX_TOP - 18, "BUY", "monox", 8, MINT, g)
        # the target, ten risks up
        if now < T("c02", 0.0) or now >= T("c19", 0.0):
            target_g = 1.0
        else:
            target_g = ruler(v, cx(OPEN_I + 2), ENTRY, RISK, now, T("c06", 0.5), 1.6)
        if target_g >= 1:
            a = ease_out(ramp(now, T("c06", 2.1), 0.3)) if T("c02", 0.0) <= now < T("c19", 0.0) else 1.0
            level(v, X0, AXIS_X, TARGET, AMBER, a, 2.0)
            tag(v, AXIS_X, TARGET - 12, "TARGET", AMBER, a, 8, anchor="r")
            hit_t = T("c06", 0.9 + 1.5 * (HIT_I - OPEN_I - 4) / (HIT_I - OPEN_I - 4))
            sparks(v, cx(HIT_I), TARGET, now, hit_t, 22, AMBER)
            if now < T("c02", 0.0) or now >= T("c19", 0.0):
                sparks(v, cx(HIT_I), TARGET, now, 0.6, 22, AMBER)
                chip(v, cx(HIT_I) - 60, TARGET - 46, "TARGET", "HIT", AMBER, now, 0.9, 11)
        # c07: thousands of trades launch; only a handful get there (a drawing)
        if T("c07", 0.0) <= now < T("c08", 0.4):
            self.launches(v, now, T)
        if T("c07", 0.3) <= now < T("c08", 0.6):
            g = ease_out(ramp(now, T("c07", 0.3), 1.2))
            chip(v, 160, 470, "TRADES", f"{int(E.value('trades') * g):,}" if g < 1 else E["trades"], CYAN, now, T("c07", 0.3), 19)
            chip(v, 390, TARGET + 60, "GOT THERE", E["hits"], AMBER, now, T("c07", 2.6), 19)

    def launches(self, v: View, now: float, T) -> None:  # noqa: N803
        rng = np.random.default_rng(4)
        t0 = T("c07", 0.2)
        for k in range(90):
            ts = t0 + k * 0.035
            u = now - ts
            if u <= 0:
                continue
            reach = k % 11 == 5
            peak = TARGET if reach else ENTRY - rng.uniform(40, 330)
            x = rng.uniform(cx(OPEN_I + 2), 500)
            dur = 0.9
            g = min(1.0, u / dur)
            y = ENTRY + (peak - ENTRY) * (1 - (1 - g) ** 2)
            if reach:
                triangle(v, x, y, 4.5, AMBER if g >= 1 else MINT, 1.0)
            else:
                fade = 1 - ramp(now, ts + dur, 0.5)
                triangle(v, x, y + 60 * max(0.0, u - dur) ** 2, 4.0, MINT if g < 1 else SLATE, fade)

    # --- S: the suspects -----------------------------------------------------------------
    def zone_s(self, v: View, now: float, T) -> None:  # noqa: N803
        if not v.visible(0, 960, 580, 1420) or not (T("c08", 0.0) <= now < T("c12", 0.9)):
            return
        v.cv.alpha = 1 - ramp(now, T("c12", 0.3), 0.6)
        self._suspects(v, now, T)
        v.cv.alpha = 1.0

    def _suspects(self, v: View, now: float, T) -> None:  # noqa: N803
        nf = E.value("features")
        dead = ease_out(ramp(now, T("c10", 0.1), 0.5))
        g_all = ramp(now, T("c08", 0.5), 1.2)
        for k in range(nf):
            r, c = divmod(k, 9)
            x, y = SX0 + c * 54, SY0 + r * 40
            g = ease_out(ramp(g_all, k / nf * 0.8, 0.2))
            if g <= 0:
                continue
            col = CYAN if dead < 1 else "#2A3448"
            v.rect(x, y, x + 44, y + 30, "#0B1220", 0.9 * g, r=3)
            v.frame_rect(x, y, x + 44, y + 30, col, (0.8 - 0.5 * dead) * g, w=1.0)
            v.rect(x + 6, y + 8, x + 6 + 20 + 10 * math.sin(k), y + 11, col, 0.6 * g)
            v.rect(x + 6, y + 17, x + 30, y + 20, col, 0.35 * g)
            if dead > 0:
                v.line([(x + 8, y + 6), (x + 36, y + 24)], ROSE, 0.7 * dead * g, 1.4)
        # the four named suspects, as they are said
        names = [("rej_trend", 0.0), ("rej_vol", 0.62), ("rej_gap", 1.42), ("rej_day", 2.0)]
        for k, (cid, off) in enumerate(names):
            x, y = 150 + (k % 2) * 276, 1345 + (k // 2) * 74
            a = chip(v, x, y, "SUSPECT", E[cid], ROSE if dead > 0.5 else CYAN, now, T("c09", off), 15)
            if a > 0 and dead > 0:
                w = v.measure(E[cid], "monox", 15 * 1.35) / 2 + 6
                v.line([(x - w, y + 6), (x - w + 2 * w * dead, y + 6)], ROSE, dead, 2.2)
        if now >= T("c10", 0.3):
            chip(v, 288, 1012, "VERDICT", "NO EFFECT", ROSE, now, T("c10", 0.3), 16)

    # --- Q: the concentration ------------------------------------------------------------
    def zone_q(self, v: View, now: float, T) -> None:  # noqa: N803
        if not v.visible(620, 960, 1200, 1420) or not (T("c12", 0.0) <= now < T("c15", 0.9)):
            return
        v.cv.alpha = 1 - ramp(now, T("c15", 0.2), 0.6)
        self._concentration(v, now, T)
        v.cv.alpha = 1.0

    def _concentration(self, v: View, now: float, T) -> None:  # noqa: N803
        top = E.value("q1_rate")
        for k in range(5):
            q = k + 1
            rate = E.value(f"q{q}_rate")
            t0 = T("c12", 0.6 + 0.08 * k) if q < 5 else T("c13", 0.3)
            g = ease_out(ramp(now, t0, 0.7))
            h = 270 * rate / top * g
            col = MINT if q == 1 else (ROSE if q == 5 else "#3A4660")
            v.rect(QX[k] - 30, QBASE - 270, QX[k] + 30, QBASE, "#0E1726", 0.8)
            v.rect(QX[k] - 30, QBASE - h, QX[k] + 30, QBASE, col, 0.95)
            if 0 < g < 1:
                sparks(v, QX[k], QBASE - h, now, t0 + 0.4, 10, col)
            if q in (1, 5) and g > 0.5:
                v.text(QX[k], QBASE - h - 12, E[f"q{q}_rate"], "monox", 20, INK, ramp(now, t0 + 0.4, 0.2), anchor="ms")
        v.text(QX[0], QBASE + 26, "NARROWEST", "monox", 12, MINT, 1.0, anchor="ms")
        v.text(QX[4], QBASE + 26, "WIDEST", "monox", 12, ROSE, 1.0, anchor="ms")
        v.text(QX[2], QBASE + 56, "HOW OFTEN TRADES HIT THE TARGET · BY BOX WIDTH", "mono", 11, INK, 0.7, anchor="ms")
        if now >= T("c14", 0.0):
            g = ease_out(ramp(now, T("c14", 0.0), 0.5))
            y1 = QBASE - 270 - 20
            y5 = QBASE - 270 * E.value("q5_rate") / top - 20
            v.line([(QX[0], y1), (QX[0] + (QX[4] - QX[0]) * g, y1)], AMBER, 0.9, 1.6)
            v.line([(QX[4], y1), (QX[4], y1 + (y5 - y1) * g)], AMBER, 0.9 * g, 1.6)
            chip(v, (QX[0] + QX[4]) / 2, y1 - 40, "NARROWEST VS WIDEST", E["ratio"], AMBER, now, T("c14", 0.4), 18)

    # --- W: the wide day, beside the narrow one --------------------------------------------
    def zone_w(self, v: View, now: float, T) -> None:  # noqa: N803
        if now < T("c15", 0.0) or now >= T("c17", 0.8):
            return
        if not v.visible(620, -600, 1200, 900):
            return
        chart(v, now, DAY_W, WX0, N_C - 1, W_TOP, W_BOT, 0.9, 1.0)
        level(v, WX0, WX0 + 520, W_BOT, ROSE, 0.9, 2.4)
        g = ruler(v, WX0 + 3 * STEP + 40, W_TOP, W_BOT - W_TOP, now, T("c15", 0.6), 1.8, AMBER, 3.0)
        g2 = ruler(v, cx(OPEN_I + 2), ENTRY, RISK, now, T("c15", 0.6), 1.8, AMBER, 3.0)
        if g >= 1:
            level(v, WX0, WX0 + 520, W_TARGET, AMBER, 1.0, 4.0)
            v.text(WX0 + 260, W_TARGET - 30, "TARGET", "ib", 44, AMBER, 1.0, anchor="ms")
        if g2 >= 1:
            v.text(288, TARGET - 30, "TARGET", "ib", 44, AMBER, 1.0, anchor="ms")
        a = ease_out(ramp(now, T("c15", 0.4), 0.4))
        v.text(288, 960, "NARROW DAY", "ib", 50, MINT, a, anchor="ms")
        v.text(WX0 + 260, 960, "WIDE DAY", "ib", 50, ROSE, a, anchor="ms")
        if now >= T("c16", 1.4):
            b = ease_out(ramp(now, T("c16", 1.4), 0.5))
            v.text(288, TARGET + 90, "CLOSE", "ib", 40, MINT, b, anchor="ms")
            v.text(WX0 + 260, W_TARGET + 110, "FAR", "ib", 40, ROSE, b, anchor="ms")

    # --- F: fees as a share of the risk ----------------------------------------------------
    def zone_f(self, v: View, now: float, T) -> None:  # noqa: N803
        if now < T("c17", 0.0) or not v.visible(0, 1520, 580, 1980):
            return
        top = E.value("q1_cost")
        base = 1880.0
        xs = [80.0 + k * 104 for k in range(5)]
        v.text(288, base + 56, "FEES AS A SHARE OF YOUR RISK · BY BOX WIDTH", "mono", 11, INK, 0.75, anchor="ms")
        for k in range(5):
            q = k + 1
            t0 = T("c18", 0.2 + 0.1 * k)
            g = ease_out(ramp(now, t0, 0.6))
            h = 250 * E.value(f"q{q}_cost") / top * g
            col = ROSE if q == 1 else "#5A2A3A"
            v.rect(xs[k] - 32, base - 250, xs[k] + 32, base, "#0E1726", 0.8)
            v.rect(xs[k] - 32, base - h, xs[k] + 32, base, col, 0.95)
        v.text(xs[0], base + 26, "NARROWEST", "monox", 12, ROSE, 1.0, anchor="ms")
        v.text(xs[4], base + 26, "WIDEST", "monox", 12, INK, 0.8, anchor="ms")
        if now >= T("c18", 1.4):
            focus_ring(v, xs[0], base - 125, now, T("c18", 1.4), ROSE, 10, 110, 0.9)
            chip(v, 380, base - 300, "NARROW DAYS", "FEES BITE", ROSE, now, T("c18", 1.6), 16)
        # c17: hits up, but not profit
        if T("c17", 0.6) <= now < T("c18", 0.2):
            chip(v, 288, 1660, "MORE TARGET HITS", "NOT MORE PROFIT", ROSE, now, T("c17", 1.2), 17)


__all__ = ["World", "TARGET", "BOX_TOP", "BOX_BOT", "W_TARGET"]
