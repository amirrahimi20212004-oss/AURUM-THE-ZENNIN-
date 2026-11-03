"""Episode 11's world: the closest Aurum has come, as one stage.

Zones, in world units (design px at zoom 1):

    C  the opening drift          x 20-556,   y 300-880   (the rule, drawn; P808's real average path)
    $  what it earns              x 640-1176, y 300-880   (per $1,000 risked, at three cost levels)
    I  the research log           x 20-556,   y 1000-1280 (the 27 ideas and their real statuses)
    R  the coin-flip test         x 640-1176, y 980-1320  (P912's 1,000 random-direction results)
    T  the catch                  x 20-556,   y 1400-1820 (2,973 trades; the best 29 removed)
    P  the proof                  x 640-1176, y 1400-1820 (the pass mark; the years needed)

Only the rule's diagram in C (the box, the opening candle, the two arrows) is
a drawing; the overlay says so while it shows. Everything else is drawn from
project/evidence.json, and the only figures shown are its claims.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from gsv.core import ease_out, ramp
from gsv.stage import (
    AMBER, CYAN, INK, MINT, ROSE, SLATE, View, chip, dashed, focus_ring, grid, level, sparks, specks,
    time_box, triangle,
)

from .data import E, series

# --- C: time runs left to right; the first half hour is widened so five minutes can be seen ----
CX0, CX_30, CX1 = 60.0, 270.0, 530.0  # 9:30, 10:00, 16:00
BP0, BP_PX = 700.0, 46.0  # zero drift, px per basis point


def tx(minutes: float) -> float:
    """x of a time, in minutes after 9:30."""
    if minutes <= 30:
        return CX0 + (CX_30 - CX0) * minutes / 30
    return CX_30 + (CX1 - CX_30) * (minutes - 30) / 360


def tmin(label: str) -> float:
    if label == "close":
        return 390.0
    h, m = (int(x) for x in label.split(":"))
    return (h * 60 + m) - (9 * 60 + 30)


PROFILE = series("p808_profile")["rows"]
PATH = [(tx(0), BP0)] + [(tx(tmin(r["time"])), BP0 - BP_PX * r["mean"]) for r in PROFILE]
BAND = [(tx(tmin(r["time"])), BP0 - BP_PX * r["ci95"][1], BP0 - BP_PX * r["ci95"][0]) for r in PROFILE]

# --- I: the inventory --------------------------------------------------------------------------
INV = series("inventory")
NO_VERDICT = ("UNTESTED", "INSUFFICIENT", "ACTIVE")
IX0, IY0, ICW, ICH, IGX, IGY = 27.0, 1030.0, 52.0, 66.0, 58.0, 76.0


def card_xy(k: int) -> tuple[float, float]:
    r, c = divmod(k, 9)
    return IX0 + c * IGX, IY0 + r * IGY


OPEN_K = next(k for k, r in enumerate(INV) if r["id"] == "AUR-S14")

# --- R: the coin-flip test --------------------------------------------------------------------
RN = series("random_null")
DRAWS = np.array(RN["draws"])
OBS = float(RN["observed"])
RLO, RHI = -0.06, 0.06
RX0, RX1, RBASE = 680.0, 1140.0, 1270.0
BINS = 46
_b = np.clip(((DRAWS - RLO) / (RHI - RLO) * BINS).astype(int), 0, BINS - 1)
STACK = []  # (x, y, at least as good as the real directions)
_h = np.zeros(BINS, int)
for v, b in sorted(zip(DRAWS, _b, strict=True), key=lambda p: p[0]):
    x = RX0 + (b + 0.5) * (RX1 - RX0) / BINS
    STACK.append((x, RBASE - 5.2 * _h[b], v >= OBS))
    _h[b] += 1
OBS_X = RX0 + (OBS - RLO) / (RHI - RLO) * (RX1 - RX0)

# --- T: the trades ----------------------------------------------------------------------------
TR = np.array(series("trades_r_base")["values"])
ORDER = np.argsort(TR)
TOP = set(ORDER[-E.value("top1_n"):].tolist())


@dataclass
class World:
    key: str = "stage"

    def draw(self, v: View, now: float, T) -> None:  # noqa: N803
        grid(v, -900, -900, 2100, 2700)
        specks(v, now, -600, -600, 1800, 2400)
        # each zone shows while the camera is on it and fades once it has left, so nothing
        # shows through a later shot; all of them return for the final pull-back
        every = T("c16", 0.0)
        for zone, t_end in ((self.zone_i, T("c03", 0.9)), (self.zone_c, T("c07", 0.9)), (self.zone_money, T("c09", 0.9)),
                            (self.zone_r, T("c12", 0.9)), (self.zone_t, T("c14", 0.9)), (self.zone_p, 1e9)):
            if now >= every:
                v.cv.alpha = ease_out(ramp(now, every, 0.6)) if now < every + 0.6 and t_end < every else 1.0
            elif now >= t_end:
                continue
            else:
                v.cv.alpha = 1 - ramp(now, t_end - 0.5, 0.5)
            zone(v, now, T)
            v.cv.alpha = 1.0

    # --- I: 27 ideas ------------------------------------------------------------------------
    def zone_i(self, v: View, now: float, T) -> None:  # noqa: N803
        if not v.visible(0, 990, 580, 1290):
            return
        lit = ease_out(ramp(now, T("c02", 0.0), 0.4))
        for k, row in enumerate(INV):
            x, y = card_xy(k)
            g = ease_out(ramp(now, T("c01", 0.2) + 0.04 * k, 0.25)) if now < T("c17", 0.0) else 1.0
            if g <= 0:
                continue
            word = row["status"].split(" (")[0].split(";")[0].split(":")[0].split(",")[0].split(" / ")[0]
            is_open = k == OPEN_K
            col = MINT if is_open else (SLATE if word.startswith(NO_VERDICT) else ROSE)
            dim = 1.0 if (is_open or lit <= 0) else 1 - 0.55 * lit
            v.rect(x, y, x + ICW, y + ICH, "#0B1220", 0.92 * g, r=4)
            v.frame_rect(x, y, x + ICW, y + ICH, col, (0.95 if is_open else 0.7) * g * dim, w=1.2 if not is_open else 1.0 + 1.6 * lit)
            v.text(x + 5, y + 12, row["id"].replace("AUR-", ""), "mono", 6.5, INK, 0.6 * g * dim)
            lines: list[str] = []  # whole phrases per line, so a status like NO EDGE FOUND stays one statement
            for p in word.split(" "):
                if lines and v.measure(lines[-1] + " " + p, "monox", 5.6) <= ICW - 6:
                    lines[-1] += " " + p
                else:
                    lines.append(p)
            for j, p in enumerate(lines[:3]):
                v.text(x + ICW / 2, y + 32 + j * 9, p, "monox", 5.6, col, g * dim, anchor="ms")
        if lit > 0:
            x, y = card_xy(OPEN_K)
            focus_ring(v, x + ICW / 2, y + ICH / 2, now, T("c02", 0.1), MINT, 20, 110, 0.9)
            chip(v, x + ICW / 2, y - 26, E["open_lead_status"], E["open_lead"], MINT, now, T("c02", 0.3), 11)

    # --- C: the rule and the drift -----------------------------------------------------------
    def zone_c(self, v: View, now: float, T) -> None:  # noqa: N803
        if not v.visible(0, 280, 580, 900) or now < T("c03", -0.5):
            return
        a0 = ease_out(ramp(now, T("c03", -0.3), 0.4))
        v.line([(CX0, BP0), (CX1, BP0)], "#2A3A5A", a0, 1.0)
        v.line([(CX_30, BP0 - 4), (CX_30, BP0 + 4)], "#2A3A5A", a0, 1.0)
        v.text(CX0 - 6, BP0 + 62, "OPEN", "monox", 11, INK, 0.7 * a0)
        v.text(CX1, BP0 + 62, "CLOSE", "monox", 11, INK, 0.7 * a0, anchor="rs")
        v.text((CX_30 + CX1) / 2, BP0 + 62, "FIRST HALF HOUR WIDENED", "mono", 8, SLATE, a0, anchor="ms")
        # the rule (a drawing): the first five minutes, the box, the two choices
        x5 = tx(E.value("rule_window_min"))
        g = ease_out(ramp(now, T("c03", 0.6), 0.5))
        if g > 0:
            v.rect(CX0, BP0 - 50, x5, BP0 + 20, CYAN, 0.12 * g)
            v.frame_rect(CX0, BP0 - 50, x5, BP0 + 20, CYAN, 0.95 * g, w=1.6)
            v.line([(CX0 + 17, BP0 - 46), (CX0 + 17, BP0 + 14)], MINT, g, 1.4)  # the opening candle (drawn)
            v.rect(CX0 + 10, BP0 - 36, CX0 + 24, BP0 + 4, MINT, g)
            time_box(v, CX0 + 17, BP0 - 84, E["rule_open_12h"], now, T("c03", 1.4), 15)
            v.text((CX0 + x5) / 2, BP0 + 40, f"{E['rule_window_min']} MIN", "monox", 11, CYAN, g, anchor="ms")
            focus_ring(v, (CX0 + x5) / 2, BP0 - 15, now, T("c03", 0.9), CYAN, 10, 90, 0.7)
        if T("c04", 0.0) <= now < T("c06", 0.0):
            gu = ease_out(ramp(now, T("c04", 0.1), 0.3))
            gd = ease_out(ramp(now, T("c04", 0.7), 0.3))
            triangle(v, x5 + 30, BP0 - 56 - 12 * gu, 12, MINT, gu)
            v.text(x5 + 50, BP0 - 54 - 12 * gu, "UP? BUY", "monox", 13, MINT, gu)
            triangle(v, x5 + 30, BP0 + 30 + 12 * gd, 12, ROSE, gd, up=False)
            v.text(x5 + 50, BP0 + 36 + 12 * gd, "DOWN? SELL", "monox", 13, ROSE, gd)
        if T("c05", 0.0) <= now < T("c06", 0.4):
            ge = ease_out(ramp(now, T("c05", 0.2), 0.8))
            xe = tx(385)
            dashed(v, x5 + 8, BP0 - 15, x5 + 8 + (xe - x5 - 8) * ge, BP0 - 15, CYAN, 0.9, 2.0, on=10, off=7, phase=now * 24)
            v.text((x5 + xe) / 2, BP0 - 26, "HOLD", "monox", 12, CYAN, ge, anchor="ms")
            if ge >= 1:
                time_box(v, xe, BP0 - 56, E["rule_exit_12h"], now, T("c05", 1.0), 15)
        # the real average path (P808), drawn as the camera follows it
        if now >= T("c06", 0.0):
            gp = ease_out(ramp(now, T("c06", 0.2), 2.6)) if now < T("c17", 0.0) else 1.0
            n = 1 + int((len(PATH) - 1) * gp)
            band_pts = BAND[: max(0, n - 1)]
            if len(band_pts) > 1:  # one shape: no overlaps, so no steps
                v.poly([(x, t) for x, t, _ in band_pts] + [(x, b) for x, _, b in band_pts[::-1]], CYAN, 0.13)
            pts = PATH[:n]
            if len(pts) > 1:
                v.line(pts, MINT, 1.0, 2.6)
                v.dot(*pts[-1], 3.5, INK, 1.0)
                if gp < 1:
                    sparks(v, pts[-1][0], pts[-1][1], now, now - 0.15, 6, MINT, seed=n)
            v.text(CX0, BP0 + 90, f"AVERAGE OF {E['p808_sessions']} DAYS, IN THE FIRST MOVE'S DIRECTION", "monox", 10, INK, 0.85 * ease_out(ramp(now, T("c06", 0.3), 0.4)))
            v.text(CX0, BP0 + 108, "SHADED: WHERE THE TRUE AVERAGE LIKELY SITS", "mono", 9, CYAN, 0.75 * ease_out(ramp(now, T("c06", 1.0), 0.4)))
            if now >= T("c06b", 0.2):
                xc, yc = PATH[-1]
                chip(v, xc - 40, yc - 40, "BY THE CLOSE", f"{E['drift_cents']} PER {E['usd_100']}", AMBER, now, T("c06b", 0.3), 12)

    # --- $: per $1,000 risked ----------------------------------------------------------------
    def zone_money(self, v: View, now: float, T) -> None:  # noqa: N803
        if not v.visible(620, 280, 1200, 900) or now < T("c07", -0.4):
            return
        x0, width, vmax = 690.0, 420.0, 80.0
        v.text(x0, 380, f"PER TRADE · RISKING {E['stake_usd']}", "monox", 15, INK, 0.9)
        rows = (("BEFORE COSTS", "usd_gross", MINT, T("c07", 0.6)), ("NORMAL COSTS", "usd_base", AMBER, T("c08", 0.2)),
                ("HIGHER COSTS", "usd_cons", ROSE, T("c08", 1.9)))
        for k, (name, cid, col, t0) in enumerate(rows):
            y = 440 + 90 * k
            g = ease_out(ramp(now, t0, 0.8))
            a = ease_out(ramp(now, t0 - 0.2, 0.3))
            v.text(x0, y - 10, name, "monox", 13, col, a)
            v.rect(x0, y, x0 + width, y + 34, "#0E1726", 0.85 * a)
            w = width * E.value(cid) / vmax * g
            v.rect(x0, y, x0 + w, y + 34, col, 0.95 * a)
            if 0 < g < 1:
                sparks(v, x0 + w, y + 17, now, t0 + 0.3, 10, col)
            v.text(x0 + w + 10, y + 27, E[cid], "monox", 20, INK, ease_out(ramp(now, t0 + 0.5, 0.2)))
        if now >= T("c08b", 0.1):
            chip(v, 908, 780, "OUR BROKER'S REAL COSTS", E["ftmo_decision"], AMBER, now, T("c08b", 0.3), 17)

    # --- R: 1,000 coins ----------------------------------------------------------------------
    def zone_r(self, v: View, now: float, T) -> None:  # noqa: N803
        if not v.visible(620, 960, 1200, 1340) or now < T("c09", -0.4):
            return
        g = ramp(now, T("c09", 0.5), 1.6)
        n = int(len(STACK) * g)
        hot = ease_out(ramp(now, T("c10", 0.2), 0.4))
        for k, (x, y, ge) in enumerate(STACK[:n]):
            col = MINT if (ge and hot > 0) else "#3A4660"
            v.dot(x, y, 2.0, col, 1.0 if ge else 0.85)
        v.line([(RX0, RBASE + 6), (RX1, RBASE + 6)], "#2A3A5A", 1.0, 1.0)
        v.text((RX0 + RX1) / 2, RBASE + 30, f"{E['rand_draws']} COIN FLIPS · THEIR AVERAGE RESULT", "monox", 12, INK, 0.85, anchor="ms")
        if now >= T("c09", 2.0):
            a = ease_out(ramp(now, T("c09", 2.0), 0.4))
            v.line([(OBS_X, RBASE + 6), (OBS_X, RBASE - 220 * a)], AMBER, 1.0, 2.0)
            v.text(OBS_X, RBASE - 228, "THE REAL RULE", "monox", 13, AMBER, a, anchor="ms")
        if now >= T("c10", 0.3):
            chip(v, OBS_X + 10, RBASE - 120, "AS GOOD OR BETTER", f"{E['rand_ge']} OF {E['rand_draws']}", MINT, now, T("c10", 0.4), 12)

    # --- T: the best 29 trades, removed ------------------------------------------------------
    def zone_t(self, v: View, now: float, T) -> None:  # noqa: N803
        if not v.visible(0, 1380, 580, 1840) or now < T("c12", -0.4):
            return
        x0, x1, ymid = 40.0, 536.0, 1560.0
        lift = ease_out(ramp(now, T("c12", 1.2), 1.0))
        n = len(TR)
        for j, i in enumerate(ORDER):
            x = x0 + (x1 - x0) * j / (n - 1)
            r = TR[i]
            h = max(-60.0, min(140.0, 18 * r))
            if i in TOP:
                col = AMBER
                v.line([(x, ymid - lift * 120), (x, ymid - h - lift * 120)], col, 1.0 - 0.7 * lift, 1.0)
            else:
                v.line([(x, ymid), (x, ymid - h)], MINT if r > 0 else ROSE, 0.55, 0.5)
        v.line([(x0, ymid), (x1, ymid)], "#2A3A5A", 1.0, 1.0)
        v.text(x0, 1640, f"{E['dv_n']} TRADES, SMALLEST TO LARGEST", "monox", 12, INK, 0.85)
        if lift > 0:
            v.text(x1, ymid - 150 - 120 * lift, f"THE BEST {E['top1_n']} ({E['top1_pct']})", "monox", 13, AMBER, lift, anchor="rs")
        # the average per trade, with and without them
        avg = E.value("usd_base") + (E.value("usd_ex_top1") - E.value("usd_base")) * ease_out(ramp(now, T("c13", 0.2), 1.0))
        yb, scale = 1740.0, 2.4
        col = MINT if avg > 0 else ROSE
        v.line([(x0, yb), (x1, yb)], "#2A3A5A", 1.0, 1.0)
        v.text(x0, yb - 70, "AVERAGE PER TRADE", "monox", 12, INK, 0.85)
        top = yb - avg * scale
        v.rect(260, min(yb, top), 330, max(yb, top), col, 0.95)
        label = E["usd_base"] if now < T("c13", 0.2) else (E["usd_ex_top1"] if now >= T("c13", 1.2) else "")
        if label:
            v.text(345, top + (8 if avg > 0 else 14), label, "monox", 20, INK, 1.0)

    # --- P: the pass mark and the years ------------------------------------------------------
    def zone_p(self, v: View, now: float, T) -> None:  # noqa: N803
        if not v.visible(620, 1380, 1200, 1840) or now < T("c14", -0.4):
            return
        x0, base, ppx = 700.0, 1600.0, 120.0
        outer = v.cv.alpha
        if now < T("c16", 0.0):  # the gauge steps aside for the years
            v.cv.alpha = outer * (1 - ramp(now, T("c15", 0.0), 0.5))
        need = -math.log10(E.value("alpha"))
        got = -math.log10(E.value("holm_disc"))
        v.text(x0, 1440, "STRENGTH OF EVIDENCE", "monox", 13, INK, 0.9)
        g = ease_out(ramp(now, T("c14", 0.4), 1.0))
        yn = base - need * ppx
        level(v, x0, x0 + 420, yn, MINT, 1.0, 2.0)
        v.text(x0 + 420, yn - 8, "PASS MARK, SET BEFORE TESTING", "monox", 11, MINT, 1.0, anchor="rs")
        yg = base - got * ppx * g
        v.rect(x0 + 150, yg, x0 + 230, base, ROSE, 0.95)
        v.line([(x0, base), (x0 + 420, base)], "#2A3A5A", 1.0, 1.0)
        if g >= 1:
            v.text(x0 + 245, yg + 12, "OURS: SHORT", "monox", 14, ROSE, ease_out(ramp(now, T("c14", 1.4), 0.3)))
        v.cv.alpha = outer
        # the years: data so far against what proof would need
        if now >= T("c15", 0.0):
            yy = 1790.0
            per = 26.0
            have = (E.value("ho_last_year") - E.value("first_year")) + 0.75  # the holdout ends 2026-09-30 (P911)
            gy = ease_out(ramp(now, T("c15", 0.3), 0.8))
            v.text(x0, yy - 14, f"DATA SO FAR: {E['first_year']}–{E['ho_last_year']}", "monox", 12, CYAN, 1.0)
            v.rect(x0, yy, x0 + per * have * gy, yy + 18, CYAN, 0.9)
            gn = ease_out(ramp(now, T("c15", 1.0), 0.9))
            v.frame_rect(x0, yy + 30, x0 + per * E.value("years_needed") * gn, yy + 48, AMBER, 1.0, w=1.6)
            v.text(x0, yy + 66, f"NEEDED: ABOUT {E['years_needed']} YEARS", "monox", 12, AMBER, gn)


__all__ = ["World", "card_xy", "OPEN_K", "OBS_X", "RBASE", "tx", "PATH"]
