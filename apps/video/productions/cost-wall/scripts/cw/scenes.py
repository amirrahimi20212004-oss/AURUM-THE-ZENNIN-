"""Episode 12's world: the cost wall, as one stage.

Zones, in world units (design px at zoom 1):

    Y  steady for 19 years     x 20-556,   y 300-780   (P810's yearly results with their 95% ranges)
    M  15 markets              x 640-1176, y 300-780   (P810's per-market average trade)
    W  the wall                x 20-556,   y 900-1420  (what the signal survives vs what trading costs, cents per $100)
    F  the fake                x 640-1176, y 900-1420  (P812's 80 features; the week of the month)
    B  the blueprint           x 20-556,   y 1500-1990 (four steps; three met)

Every bar and dot is drawn from project/evidence.json; the only figures shown
are its claims. The 80 cards stand for the 80 features (the count is the
claim; their order is not data).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from gsv.core import ease_out, ramp
from gsv.stage import (
    AMBER, CYAN, INK, MINT, ROSE, SLATE, View, chip, dashed, focus_ring, grid, level, sparks, specks,
)

from .data import E, series

ANNUAL = series("annual")["rows"]
MARKETS = series("markets")["rows"]

# W: the wall's scale, cents per $100 (one basis point of $100 is one cent)
WX0, WPX = 60.0, 135.0  # x of 0 cents, px per cent
WALL_X = WX0 + WPX * E.value("cost_c")
BAR_Y = 1190.0


def wx(cents: float) -> float:
    return WX0 + WPX * cents


@dataclass
class World:
    key: str = "stage"

    def draw(self, v: View, now: float, T) -> None:  # noqa: N803
        grid(v, -900, -900, 2100, 2700)
        specks(v, now, -600, -600, 1800, 2500)
        every = T("c17", -0.2)
        spans = ((self.zone_y, T("c01", -0.5), T("c05", 0.9)), (self.zone_m, T("c04", -0.4), T("c05", 0.9)),
                 (self.zone_w, T("c05", -0.4), 1e9), (self.zone_f, T("c08", -0.4), T("c10", 0.9)),
                 (self.zone_b, T("c10", -0.4), 1e9))
        for zone, t0, t1 in spans:
            if now >= every and zone in (self.zone_y,):
                v.cv.alpha = ease_out(ramp(now, every, 0.6))  # the loop returns to the opening shot
            elif not (t0 <= now < t1):
                continue
            else:
                v.cv.alpha = 1 - ramp(now, t1 - 0.5, 0.5) if t1 < 1e8 else 1.0
            zone(v, now, T)
            v.cv.alpha = 1.0

    # --- Y: nineteen years ------------------------------------------------------------------
    def zone_y(self, v: View, now: float, T) -> None:  # noqa: N803
        x0, x1, y0, ppr = 60.0, 520.0, 560.0, 260.0  # zero line, px per R
        n = len(ANNUAL)
        g = ramp(now, T("c01", 0.2), 1.4) if now < T("c17", -0.2) else 1.0
        v.line([(x0, y0), (x1, y0)], "#2A3A5A", 1.0, 1.0)
        mean = float(np.mean([r["mean"] for r in ANNUAL]))
        for k, r in enumerate(ANNUAL[: max(1, int(n * g + 0.999))]):
            x = x0 + (x1 - x0) * k / (n - 1)
            lo, hi = r["ci95"]
            v.line([(x, y0 - hi * ppr), (x, y0 - lo * ppr)], SLATE, 0.8, 1.2)
            col = MINT if r["mean"] > 0 else ROSE
            v.dot(x, y0 - r["mean"] * ppr, 5.0, col, 1.0)
        if g >= 1:
            a = ease_out(ramp(now, T("c03", 0.6), 0.5)) if now < T("c17", -0.2) else 1.0
            dashed(v, x0, y0 - mean * ppr, x1, y0 - mean * ppr, AMBER, a, 2.0, on=10, off=6, phase=now * 20)
            v.text(x0, y0 + 100, "THE AVERAGE YEAR (DASHED): IT DOESN'T DRIFT", "monox", 11, AMBER, a)
        v.text(x0, y0 + 136, E["year_span"], "monox", 13, INK, 0.85)
        v.text(x1, y0 + 136, "ONE DOT PER YEAR · LINE: ITS LIKELY RANGE", "mono", 8.5, INK, 0.6, anchor="rs")
        v.text(x0, y0 - 220, "AVERAGE TRADE, YEAR BY YEAR", "monox", 13, INK, 0.9)

    # --- M: fifteen markets ------------------------------------------------------------------
    def zone_m(self, v: View, now: float, T) -> None:  # noqa: N803
        x0, top, w, h = 660.0, 360.0, 92.0, 70.0
        v.text(x0, top - 20, f"{E['mkts']} MARKETS · AVERAGE TRADE", "monox", 13, INK, 0.9)
        vmax = max(r["mean"] for r in MARKETS)
        for k, r in enumerate(MARKETS):
            row, col = divmod(k, 5)
            x, y = x0 + col * (w + 8), top + row * (h + 14)
            g = ease_out(ramp(now, T("c04", 0.1) + 0.06 * k, 0.3))
            if g <= 0:
                continue
            c = MINT if r["mean"] > 0 else ROSE
            v.rect(x, y, x + w, y + h, "#0B1220", 0.92 * g, r=4)
            v.frame_rect(x, y, x + w, y + h, c, 0.85 * g, w=1.2)
            v.text(x + w / 2, y + 22, r["symbol"], "monox", 12, INK, g, anchor="ms")
            bw = (w - 16) * abs(r["mean"]) / vmax
            v.rect(x + 8, y + h - 22, x + 8 + max(2.0, bw), y + h - 12, c, g)
        if now >= T("c04", 1.2):
            chip(v, 908, 640, "POSITIVE", f"{E['mkts_pos']} OF {E['mkts']}", MINT, now, T("c04", 1.3), 16)

    # --- W: the wall ----------------------------------------------------------------------------
    def zone_w(self, v: View, now: float, T) -> None:  # noqa: N803
        a0 = ease_out(ramp(now, T("c05", -0.2), 0.4))
        v.text(WX0, 960, f"CENTS PER {E['usd_100']} TRADED", "monox", 12, INK, 0.85 * a0)
        v.line([(WX0, BAR_Y + 40), (wx(3.6), BAR_Y + 40)], "#2A3A5A", a0, 1.0)
        for cents in range(0, 4):
            v.line([(wx(cents), BAR_Y + 36), (wx(cents), BAR_Y + 44)], "#2A3A5A", a0, 1.0)
        # the wall: what trading costs
        gw = ease_out(ramp(now, T("c05", 0.6), 0.6))
        if gw > 0:
            hgt = 250 * gw
            v.rect(WALL_X, BAR_Y + 40 - hgt, WALL_X + 34, BAR_Y + 40, ROSE, 0.95)
            for k in range(int(hgt / 22)):  # hazard stripes
                yk = BAR_Y + 40 - 22 * (k + 1)
                v.poly([(WALL_X, yk + 6), (WALL_X + 34, yk - 8), (WALL_X + 34, yk - 2), (WALL_X, yk + 12)], "#7A1028", 0.9)
            if gw < 1:
                sparks(v, WALL_X + 17, BAR_Y + 40 - hgt, now, now - 0.1, 10, ROSE, seed=int(hgt))
            v.text(WALL_X - 10, BAR_Y - 150, "WHAT TRADING", "monox", 11, ROSE, gw, anchor="rs")
            v.text(WALL_X - 10, BAR_Y - 134, "COSTS", "monox", 11, ROSE, gw, anchor="rs")
            v.text(WALL_X - 10, BAR_Y - 100, E["cost_c"], "monox", 30, INK, gw, anchor="rs")
        # the signal: what it survives
        gs = ease_out(ramp(now, T("c06", 0.4), 0.9))
        if gs > 0:
            xe = wx(E.value("tol_all_c") * gs)
            v.rect(WX0, BAR_Y - 22, xe, BAR_Y + 22, MINT, 0.95)
            if gs < 1:
                sparks(v, xe, BAR_Y, now, now - 0.1, 8, MINT, seed=int(xe))
            v.text(WX0, BAR_Y - 34, "WHAT THE SIGNAL SURVIVES", "monox", 11, MINT, gs)
            if now < T("c13", 0.4):
                v.text(xe + 10, BAR_Y + 9, E["tol_all_c"], "monox", 22, INK, ease_out(ramp(now, T("c06", 1.2), 0.3)))
        if T("c07", 0.4) <= now < T("c08", 0.0):
            focus_ring(v, WALL_X + 17, BAR_Y, now, T("c07", 0.5), ROSE, 20, 200, 1.0)
        # the gap mornings: it nearly doubles
        gg = ease_out(ramp(now, T("c13", 0.5), 1.0))
        if gg > 0:
            x0 = wx(E.value("tol_all_c"))
            x1 = x0 + (wx(E.value("tol_gap_c")) - x0) * gg
            v.rect(x0, BAR_Y - 22, x1, BAR_Y + 22, MINT, 0.6)
            v.frame_rect(x0, BAR_Y - 22, x1, BAR_Y + 22, MINT, 1.0, w=1.4)
            if gg < 1:
                sparks(v, x1, BAR_Y, now, now - 0.1, 8, MINT, seed=int(x1))
            v.text(x0 + 6, BAR_Y + 70, "BIG-GAP MORNINGS ONLY", "monox", 10, MINT, gg)
            v.text(x1 + 10, BAR_Y + 9, E["tol_gap_c"], "monox", 22, INK, ease_out(ramp(now, T("c13", 1.4), 0.3)))
        # the missing piece
        if now >= T("c16b", 0.2):
            gm = ease_out(ramp(now, T("c16b", 0.2), 0.6))
            xa, xb = wx(E.value("tol_gap_c")), WALL_X
            yb = BAR_Y + 95  # under the bar: the wall's labels stay clear
            v.line([(xa, yb - 10), (xa, yb), (xa + (xb - xa) * gm, yb), ], AMBER, 1.0, 2.2)
            if gm >= 1:
                v.line([(xb, yb), (xb, yb - 10)], AMBER, 1.0, 2.2)
                chip(v, (xa + xb) / 2, yb + 48, "THE MISSING PIECE", E["missing_c"], AMBER, now, T("c16b", 0.8), 16)

    # --- F: eighty features, one fake ----------------------------------------------------------
    def zone_f(self, v: View, now: float, T) -> None:  # noqa: N803
        n = E.value("features")
        x0, y0 = 668.0, 1000.0
        star = 34  # where the week-of-month card sits (layout, not data)
        fail = ease_out(ramp(now, T("c09", 0.4), 0.5))
        for k in range(n):
            r, c = divmod(k, 10)
            x, y = x0 + c * 48, y0 + r * 40
            g = ease_out(ramp(now, T("c08", -0.2) + 0.01 * k, 0.2))
            if g <= 0 or k == star:
                continue
            v.rect(x, y, x + 40, y + 32, "#0B1220", 0.9 * g, r=3)
            v.frame_rect(x, y, x + 40, y + 32, "#2A3448", 0.9 * g, w=1.0)
            v.rect(x + 6, y + 10, x + 26 + 6 * math.sin(k), y + 13, SLATE, 0.6 * g)
        r, c = divmod(star, 10)
        x, y = x0 + c * 48 + 20, y0 + r * 40 + 16
        pop = ease_out(ramp(now, T("c08", 1.0), 0.4))
        if pop > 0:
            col = ROSE if fail > 0.5 else AMBER
            w, h = 40 + 150 * pop, 32 + 40 * pop
            v.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, "#0B1220", 0.95, r=5)
            v.frame_rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, col, 1.0, w=2.0)
            v.text(x, y + 6, "WEEK OF THE MONTH", "monox", 9 + 5 * pop, col, pop, anchor="ms")
            if pop < 1:
                sparks(v, x, y - h / 2, now, now - 0.1, 14, AMBER, seed=7)
            if fail > 0:
                v.line([(x - w / 2 + 6, y + h / 2 - 6), (x + w / 2 - 6, y - h / 2 + 6)], ROSE, fail, 3.0)
                chip(v, x, y + h / 2 + 46, "ON NEW DATA", "FAILED", ROSE, now, T("c09", 0.6), 16)
        if now >= T("c09b", 0.2):
            chip(v, 908, 960, f"{E['features']} THINGS TESTED", "BEST-LOOKING = LUCK", ROSE, now, T("c09b", 0.3), 13)

    # --- B: the blueprint -------------------------------------------------------------------------
    def zone_b(self, v: View, now: float, T) -> None:  # noqa: N803
        steps = (
            ("A REAL SIGNAL", f"{E['years']} YEARS STEADY", "c11", True),
            ("ONLY BIG GAPS", f"{E['gap_years']} YEARS", "c12", True),
            ("TEST ON NEW DATA", f"PASSED {E['wf_years']}", "c14", True),
            ("CUT THE COST", f"MISSING {E['missing_c']}", "c15", False),
        )
        v.text(60, 1560, "THE BLUEPRINT", "monox", 15, AMBER, ease_out(ramp(now, T("c10", 0.3), 0.4)))
        for k, (title, note, cue, met) in enumerate(steps):
            y = 1610 + 92 * k
            g = ease_out(ramp(now, T(cue, 0.0), 0.35))
            if g <= 0:
                v.frame_rect(60, y, 516, y + 70, "#2A3448", 0.6, w=1.0)
                continue
            col = MINT if met else AMBER
            v.rect(60, y, 516, y + 70, "#0B1220", 0.92, r=5)
            v.frame_rect(60, y, 516, y + 70, col, g, w=1.6)
            v.text(150, y + 32, title, "monox", 17, INK, g)
            note_t = {"c11": T("c11", 1.0), "c12": T("c12b", 0.2), "c14": T("c14b", 0.2), "c15": T("c16b", 0.3)}[cue]
            v.text(150, y + 56, note, "monox", 11, col, ease_out(ramp(now, note_t, 0.3)))
            # the tick (or the open box)
            cx, cy = 100.0, y + 35
            tick = ease_out(ramp(now, (T("c16", 0.0) if met else T("c16b", 0.0)) if k < 3 else T("c16b", 0.0), 0.4))
            v.frame_rect(cx - 16, cy - 16, cx + 16, cy + 16, col, g, w=1.6)
            if met and tick > 0:
                pts = [(cx - 9, cy), (cx - 3, cy + 7), (cx + 10, cy - 9)]
                v.line(pts[:2] if tick < 0.5 else pts, MINT, 1.0, 3.0)
            if not met and tick > 0:
                v.text(cx, cy + 9, "?", "monox", 22, AMBER, tick, anchor="ms")
        if now >= T("c16", 0.2) and now < T("c16b", 0.0):
            focus_ring(v, 100, 1610 + 35, now, T("c16", 0.2), MINT, 10, 80, 0.7)


__all__ = ["World", "WALL_X", "BAR_Y", "wx"]
_ = CYAN, level
