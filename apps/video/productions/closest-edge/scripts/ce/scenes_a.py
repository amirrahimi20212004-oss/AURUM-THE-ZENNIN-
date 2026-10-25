"""Scenes 1-4: the research log, the rule, the drift, the costs.

Every keyframe is written against the narration line it illustrates
(`T("c06", 0.9)` = 0.9 s into line c06), so picture and words stay locked
whatever the voice. Positions are in the series' 576x1024 design space.
Components, sizes, colours and easing are episode 01's (gsv), imported,
not copied; see productions/AURUM_VIDEO_STYLE_BIBLE.md.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from gsv import chart as ch
from gsv.core import (
    DIM,
    GREEN,
    GREY,
    LEVEL,
    RED,
    WHITE,
    Canvas,
    clamp,
    ease_in_out,
    ease_out,
    fade_in,
    ramp,
)
from gsv.scenes import L, R, keyed, label, rise
from gsv.scenes2 import BAR_FILL, DARK_TRACK, fit

from .data import E, series

HEAD_SIZE = 21.15  # episode 01's headline size: fit("BUT WHAT HAPPENS", 242 px)


def headline2(
    cv: Canvas,
    now: float,
    lines: list[tuple[str, float, str]],
    out: float = 1.0,
    y: float = 177.0,
) -> None:
    """Episode 01's two-tone headline: line 1 white, line 2 grey, each rising in."""
    for text, t0, col in lines:
        a, dy = rise(now, t0)
        cv.text(L, y + dy, text, "xb", HEAD_SIZE, col, a * out)
        y += HEAD_SIZE * 1.16


def meta(cv: Canvas, now: float, t0: float, text: str, out: float = 1.0) -> None:
    a, dy = rise(now, t0)
    label(cv, R, 173 + dy, text, a * out, GREY, 5.0, anchor="rs", tracking=1.6)


def triangle(
    cv: Canvas, x: float, y: float, s: float, col: str, a: float, up: bool
) -> None:
    if a * cv.alpha <= 0.003:
        return
    k = cv.k
    pts = (
        [(x - s, y + s * 0.5), (x + s, y + s * 0.5), (x, y - s)]
        if up
        else [(x - s, y - s * 0.5), (x + s, y - s * 0.5), (x, y + s)]
    )
    cv.d.polygon([(px * k, py * k) for px, py in pts], fill=cv.c(col, a))


def out_of(now: float, t0: float, dur: float = 0.45) -> float:
    return 1 - ease_in_out(ramp(now, t0, dur))


# =========================================================================================
# 1. The research log: 27 families, statuses as recorded, one still open
# =========================================================================================

SHORT = {  # tile titles; the status words on the tiles are the inventory's own
    "AUR-S01": "TREND PULLBACK",
    "AUR-S02": "PULLBACK FILTERS",
    "AUR-S03": "FAILED BREAKOUT",
    "AUR-S04": "OPENING DRIVE",
    "AUR-S05": "STATE FEATURES",
    "AUR-S06": "LEVEL FEATURES",
    "AUR-S07": "NY SESSION DRIFT",
    "AUR-S08": "VOLUME STUDIES",
    "AUR-S09": "EXECUTION STATE",
    "AUR-S10": "SIGNAL CENSUS",
    "AUR-S11": "TS MOMENTUM",
    "AUR-S12": "ORB",
    "AUR-S13": "ORB FILTERS",
    "AUR-S14": "OPENING DRIFT",
    "AUR-S15": "EXTREME REVERT",
    "AUR-S16": "EXTREME REJECT",
    "AUR-S17": "GAP FADE +",
    "AUR-S18": "CLOSE MOMENTUM",
    "AUR-S19": "FORCED FLOWS",
    "AUR-S20": "MONTH-END",
    "AUR-S21": "CFD TREND",
    "AUR-S22": "LITERATURE",
    "AUR-S23": "PROXY SCREEN",
    "AUR-S24": "MNQ SESSION",
    "AUR-S25": "ACCOUNT SIZING",
    "AUR-S26": "ORDER BOOK",
    "AUR-S27": "LONDON FIX",
}


def status_chip(status: str) -> tuple[str, str]:
    """The inventory's status, shortened to its first clause, and a colour class."""
    s = status.upper()
    word = s.split("(")[0].split(";")[0].split(",")[0].split(":")[0].strip()
    word = {
        "ACTIVE ELSEWHERE": "PROTECTED",
        "UNTESTED ON GOLD": "UNTESTED",
        "REJECTED / ABANDONMENT CONDITION MET": "REJECTED",
        "ARCHIVED ON COST": "ARCHIVED",
        "TERMINATED ON FINANCING": "TERMINATED",
    }.get(word, word)
    if "INCONCLUSIVE" in s:
        return word, GREEN
    if any(w in s for w in ("UNTESTED", "ACTIVE ELSEWHERE", "INSUFFICIENT")):
        return word, DIM
    return word, RED


COLS, TILE_W, TILE_H, GAP = 5, 88.8, 47.0, 7.0
GRID_TOP = 262.0


def tile_xy(i: int) -> tuple[float, float]:
    r, c = divmod(i, COLS)
    return L + c * (TILE_W + GAP), GRID_TOP + r * (TILE_H + GAP)


@dataclass
class ResearchLog:
    key: str = "log"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        rows = series("inventory_rows")
        n = len(rows)
        open_i = next(
            i
            for i, r in enumerate(rows)
            if r["status"].upper().startswith("INCONCLUSIVE")
        )
        t_tiles = T("c01", 0.05)
        t_chips = T("c02", 0.15)
        t_dim = T("c03", 0.0)
        t_open = T("c03", 0.45)
        # camera: a slow push toward the open tile once it is revealed
        cx, cy = tile_xy(open_i)
        cx, cy = cx + TILE_W / 2, cy + TILE_H / 2
        push = ease_in_out(ramp(now, T("c03", 0.5), 1.0))
        breathe = 0.010 * ramp(now, T("c01"), 6.0)  # never still

        def P(x: float, y: float, is_open: bool) -> tuple[float, float]:  # noqa: N802
            if is_open:  # the open tile grows about its own centre
                g = 1 + 0.22 * push + breathe
                return cx + (x - cx) * g, cy + (y - cy) * g
            g = 1 - 0.035 * push + breathe  # the rest recede toward it
            return cx + (x - cx) * g, cy + (y - cy) * g

        for i, row in enumerate(rows):
            x0, y0 = tile_xy(i)
            t_i = t_tiles + 0.055 * i
            a = fade_in(now, t_i, 0.3)
            if a <= 0:
                continue
            lift = (1 - a) * 5
            is_open = i == open_i
            zz = (
                (1 + 0.22 * push + breathe) if is_open else (1 - 0.035 * push + breathe)
            )
            dim = (
                1 - 0.62 * ease_in_out(ramp(now, t_dim, 0.5)) - 0.2 * push
                if not is_open
                else 1.0
            )
            (ax, ay), (bx, by) = P(x0, y0 + lift, is_open), P(
                x0 + TILE_W, y0 + TILE_H + lift, is_open
            )
            frame_col = GREEN if is_open and now >= t_open else GREY
            frame_a = 0.35 + (0.65 * ease_out(ramp(now, t_open, 0.4)) if is_open else 0)
            cv.rect(ax, ay, bx, by, "#11151A", 0.9 * a * dim)
            cv.frame_rect(
                ax,
                ay,
                bx,
                by,
                frame_col,
                frame_a * a * dim,
                w=0.6 if not is_open else 0.9,
            )
            label(
                cv,
                ax + 5 * zz,
                ay + 10 * zz,
                row["id"].replace("AUR-", ""),
                a * dim,
                GREY,
                4.6 * zz,
                tracking=1.0,
            )
            label(
                cv,
                ax + 5 * zz,
                ay + 22 * zz,
                SHORT.get(row["id"], ""),
                a * dim,
                WHITE,
                5.2 * zz,
                tracking=0.8,
                key="b",
            )
            word, col = status_chip(row["status"])
            ca = fade_in(now, t_chips + 0.035 * i, 0.25)
            if ca > 0:
                cw = cv.measure(word, "b", 4.3 * zz, 0.6) + 6 * zz
                cv.rect(
                    ax + 5 * zz,
                    by - 15 * zz,
                    ax + 5 * zz + cw,
                    by - 5 * zz,
                    col,
                    0.16 * ca * a * dim,
                )
                label(
                    cv,
                    ax + 8 * zz,
                    by - 8 * zz,
                    word,
                    ca * a * dim,
                    col if col != DIM else GREY,
                    4.3 * zz,
                    tracking=0.6,
                    key="b",
                )
        if now >= t_open:
            zz = 1 + 0.22 * push + breathe
            (ax, ay), (bx, by) = P(*tile_xy(open_i), True), P(
                tile_xy(open_i)[0] + TILE_W, tile_xy(open_i)[1], True
            )
            ch.ring(cv, bx - 7 * zz, ay + 8 * zz, now, t_open, GREEN, 1.0, r=3.4 * zz)
            a, dy = rise(now, t_open + 0.15)
            label(
                cv,
                (ax + bx) / 2,
                ay - 6 * zz + dy,
                E["open_lead"],
                a,
                GREEN,
                6.4 * zz,
                anchor="ms",
                tracking=2.2,
                key="b",
            )

        # headline: the count follows the tiles as they arrive, then holds
        k = (
            int(clamp((now - t_tiles) / (0.055 * n) + 1e-9, 0, 1) * n)
            if now >= t_tiles
            else 0
        )
        out = out_of(now, T("c03", 1.2), 0.5)
        a, dy = rise(now, T("c01"))
        count = E["log_families"] if k >= n else str(k)
        cv.text(
            L, 177 + dy, f"{count} TRADING IDEAS.", "xb", HEAD_SIZE, WHITE, a * out
        )
        a, dy = rise(now, T("c02", 0.1))
        cv.text(
            L,
            177 + HEAD_SIZE * 1.16 + dy,
            "NONE PROVEN.",
            "xb",
            HEAD_SIZE,
            GREY,
            a * out,
        )
        meta(cv, now, T("c01", 0.3), "AURUM RESEARCH LOG", out)


# =========================================================================================
# 2. The rule, on an illustrative session
# =========================================================================================


def _session() -> tuple[list[ch.Candle], list[ch.Candle], dict]:
    """One illustrative US index session in 1-minute bars, built to obey the
    rule exactly: bars 0-4 close above the 09:30 open (long), entry at bar 5's
    open, stop 0.5 x D20 below the fill and never touched, exit at bar 385's
    open (15:55). Prices are points from the 09:30 open; D20 = 60 points is
    an illustrative average daily range, not data."""
    d20 = 60.0
    first = [  # (o, h, l, c) for 09:30-09:34, hand-shaped so the signal is readable
        (0.0, 2.4, -1.6, 1.8),
        (1.8, 3.6, 0.6, 1.1),
        (1.1, 4.4, 0.8, 3.9),
        (3.9, 4.6, 2.3, 2.9),
        (2.9, 6.6, 2.6, 6.1),
    ]
    way = [
        (0, 6.1),
        (12, 2.0),
        (30, -6.5),
        (52, -3.0),
        (90, 6.0),
        (130, 15.0),
        (170, 22.0),
        (205, 14.0),
        (245, 24.0),
        (290, 34.0),
        (325, 40.0),
        (355, 37.0),
        (380, 43.5),
        (385, 43.0),
    ]
    rest = ch.candles(
        ch.path(way, seed=812, vol=1.05), seed=812, wick=0.9, body_noise=0.25
    )
    bars = [ch.Candle(*b) for b in first] + rest[1:]
    bars[5] = ch.Candle(6.2, max(6.2, bars[5].h), bars[5].l, bars[5].c)
    pre_way = [(0, -2.0), (5, 0.5), (9, -1.0), (11, 0.4)]
    pre = ch.candles(
        ch.path(pre_way, seed=35, vol=0.5), seed=35, wick=0.5, body_noise=0.15
    )
    entry = bars[5].o
    info = {
        "d20": d20,
        "entry": entry,
        "stop": entry - 0.5 * d20,
        "exit_i": 385,
        "exit": bars[385].o,
    }
    assert bars[4].c > bars[0].o, "illustration must show an up signal"
    assert (
        min(b.l for b in bars[5:386]) > info["stop"]
    ), "the stop is not touched in the illustration"
    return pre, bars, info


PRE, DAY, INFO = _session()
NPRE = len(PRE)

STEPS = [  # (line, headline): the rule, step by step, as it is spoken
    ("c04", f"{E['rule_open_12h']} · MARKET OPENS"),
    ("c05", f"WATCH {E['rule_window_min']} MINUTES"),
    ("c06", f"UP? BUY AT {E['rule_entry_12h']}"),
    ("c07", "DOWN? BET ON A FALL."),
    ("c08", "SAFETY EXIT"),
    ("c09", f"OUT AT {E['rule_exit_12h']}"),
    ("c10", "THE BET: IT KEEPS GOING"),
]


def _v(
    i0: float, i1: float, p0: float, p1: float, y0: float = 262.0, y1: float = 600.0
) -> ch.View:
    return ch.View(L, y0, R - 34, y1, i0, i1, p0, p1)


@dataclass
class TheRule:
    key: str = "rule"

    def view(self, now: float, T) -> ch.View:  # noqa: N803
        v_open = _v(-9.5, 10.5, -4.5, 9.5)
        v_entry = _v(-7.5, 14.5, -5.5, 11.0)
        v_stop = _v(-10.0, 62.0, -36.0, 42.0)
        v_wide = _v(-14.0, 392.0, -36.0, 74.0)
        return keyed(
            [
                (T("c04", -0.6), v_open),
                (T("c06", 0.2), v_open),
                (T("c06", 0.9), v_entry),
                (T("c08", 0.0), v_entry),
                (T("c08", 0.9), v_stop),
                (T("c09", 0.1), v_stop),
                (T("c09", 1.2), v_wide),
            ],
            now,
        )

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        v = self.view(now, T)
        stop, entry = INFO["stop"], INFO["entry"]
        # pre-open bars (dim) and the 09:30 line
        pre = ch.Series(PRE)
        pre.times = [T("c04", -0.9) + 0.03 * k for k in range(NPRE)]
        pv = ch.View(v.x0, v.y0, v.x1, v.y1, v.i0 + NPRE, v.i1 + NPRE, v.p0, v.p1)
        ch.draw(
            cv,
            pre,
            pv,
            now,
            0.32,
            develop=0.05,
            body=0.62,
            wick_w=0.9,
            bull_fill=0.12,
            clip=(v.x0 - 2, v.X(-0.5)),
        )
        x_open = v.X(-0.5)
        a = fade_in(now, T("c04", 0.1), 0.4)
        cv.line([(x_open, v.y0 + 6), (x_open, v.y1 - 4)], GREY, 0.45 * a, 0.6)
        label(
            cv,
            x_open + 4,
            v.y0 + 12,
            f"{E['rule_open_12h']} OPEN",
            a,
            GREY,
            5.0,
            tracking=1.6,
        )
        y_open = ch.level(
            cv, v, DAY[0].o, LEVEL, now, T("c04", 0.5), 0.9, wipe=0.55, x_from=x_open
        )
        # the day, 1-minute bars
        s = ch.Series(DAY)
        s.schedule(0, 4, T("c05", 0.05), T("c05", 1.15))
        s.schedule(5, 5, T("c06", 0.9), T("c06", 0.9))
        s.schedule(6, len(DAY) - 1, T("c09", 0.15), T("c09", 2.1))
        wide = ease_in_out(ramp(now, T("c09", 0.1), 1.1))
        ch.draw(
            cv,
            s,
            v,
            now,
            1.0,
            develop=0.16 * (1 - wide) + 0.02,
            body=0.62,
            wick_w=1.1 - 0.5 * wide,
            bull_fill=0.14,
            fade_in=0.06,
        )
        # the first five minutes, bracketed
        a5 = fade_in(now, T("c05", 1.0), 0.3) * out_of(now, T("c08", 0.2), 0.4)
        if a5 > 0:
            xa, xb = v.X(-0.45), v.X(4.45)
            yb = v.Y(max(b.h for b in DAY[:5])) - 8
            cv.line(
                [(xa, yb + 3), (xa, yb), (xb, yb), (xb, yb + 3)], WHITE, 0.7 * a5, 0.6
            )
            label(
                cv,
                (xa + xb) / 2,
                yb - 4,
                f"FIRST {E['rule_window_min']} MINUTES",
                a5,
                WHITE,
                5.4,
                anchor="ms",
                tracking=1.8,
                key="b",
            )
        # signal: open -> close of bar 4
        g = ease_out(ramp(now, T("c06", 0.0), 0.5))
        sig_out = out_of(now, T("c09", 0.2), 0.4)
        if g > 0:
            x0, y0, x1, y1 = v.X(-0.3), y_open, v.X(4.3), v.Y(DAY[4].c)
            cv.line(
                [(x0, y0), (x0 + (x1 - x0) * g, y0 + (y1 - y0) * g)],
                GREEN,
                0.8 * sig_out,
                0.8,
            )
            cv.dot(x1, y1, 1.6, GREEN, g * sig_out)
        # legend: both directions of the rule
        for k, (cid, text, col, up) in enumerate(
            (
                ("c06", "WENT UP: BUY", GREEN, True),
                ("c07", "WENT DOWN: BET ON A FALL", RED, False),
            )
        ):
            a, dy = rise(now, T(cid, 0.15))
            a *= out_of(now, T("c08", 0.0), 0.4)
            y = 290 + 13 * k + dy
            triangle(cv, R - 4, y - 2.2, 2.4, col, a, up)
            label(cv, R - 10, y, text, a, col, 5.2, anchor="rs", tracking=1.6, key="b")
        # entry
        if now >= T("c06", 0.9):
            xe = v.X(5)
            ch.ring(cv, xe, v.Y(entry), now, T("c06", 0.95), WHITE, 1.0, r=3.2)
            ch.level(
                cv,
                v,
                entry,
                WHITE,
                now,
                T("c06", 1.0),
                0.55,
                wipe=0.5,
                x_from=xe,
                w=0.6,
            )
            a, dy = rise(now, T("c06", 1.0))
            a *= out_of(now, T("c09", 0.1), 0.4)
            label(
                cv,
                xe + 6,
                v.Y(entry) + 12 + dy,
                f"BUY {E['rule_entry_12h']}",
                a,
                WHITE,
                5.6,
                tracking=1.8,
                key="b",
            )
        # the safety exit (the stop): half a normal day's move below the fill
        if now >= T("c08", 0.4):
            ys = ch.level(
                cv, v, stop, RED, now, T("c08", 0.9), 0.9, wipe=0.55, x_from=v.X(5)
            )
            a, dy = rise(now, T("c08", 1.0))
            label(
                cv,
                v.X(5) + 6,
                ys + 11 + dy,
                f"SAFETY EXIT · LOSE ABOUT {E['stake_usd']}",
                a,
                RED,
                5.6,
                tracking=1.8,
                key="b",
            )
            # bracket on the right: a normal day's move (D20), and the half of it the exit uses
            gb = ease_out(ramp(now, T("c08", 0.6), 0.6))
            xb = R - 22
            y_top, y_mid, y_bot = v.Y(stop + INFO["d20"]), v.Y(entry), ys
            cv.line(
                [(xb, y_bot), (xb, y_bot + (y_top - y_bot) * gb)], GREY, 0.6 * gb, 0.6
            )
            for yy in (y_top, y_bot):
                cv.line([(xb - 2.5, yy), (xb + 2.5, yy)], GREY, 0.6 * gb, 0.6)
            gr = ease_out(ramp(now, T("c08", 1.1), 0.5))
            cv.line(
                [(xb + 2.5, y_bot), (xb + 2.5, y_bot + (y_mid - y_bot) * gr)],
                RED,
                0.9 * gr,
                1.1,
            )
            a, dy = rise(now, T("c08", 1.2))
            a *= out_of(now, T("c09", 0.1), 0.4)
            label(
                cv,
                xb - 4,
                y_top - 4 + dy,
                "A NORMAL DAY'S MOVE",
                a,
                GREY,
                4.6,
                anchor="rs",
                tracking=1.2,
            )
            label(
                cv,
                xb - 4,
                y_top + 4.5 + dy,
                f"AVERAGE OF THE LAST {E['rule_lookback']} DAYS",
                a,
                GREY,
                4.6,
                anchor="rs",
                tracking=1.2,
            )
            ah = fade_in(now, T("c08", 1.3), 0.4) * out_of(now, T("c09", 0.1), 0.4)
            label(
                cv,
                xb - 4,
                (y_mid + y_bot) / 2 + 2,
                "HALF",
                ah,
                RED,
                4.6,
                anchor="rs",
                tracking=1.2,
                key="b",
            )
        # time exit
        if now >= T("c09", 1.0):
            xx = v.X(INFO["exit_i"])
            a = fade_in(now, T("c09", 1.0), 0.4)
            cv.line([(xx, v.y0 + 22), (xx, v.y1 - 4)], GREY, 0.45 * a, 0.6)
            a, dy = rise(now, T("c09", 1.1))
            label(
                cv,
                xx - 4,
                v.y0 + 30 + dy,
                f"OUT AT {E['rule_exit_12h']}",
                a,
                WHITE,
                5.6,
                anchor="rs",
                tracking=1.8,
                key="b",
            )
            label(
                cv,
                xx - 4,
                v.y0 + 39 + dy,
                "NEAR THE CLOSE",
                a,
                GREY,
                4.6,
                anchor="rs",
                tracking=1.4,
            )
            if now >= T("c09", 2.1):
                ch.ring(
                    cv, xx, v.Y(INFO["exit"]), now, T("c09", 2.1), WHITE, 1.0, r=3.0
                )
        # the bet: the opening direction persists to the close
        gd = ease_out(ramp(now, T("c10", 0.1), 0.9))
        if gd > 0:
            x0, y0 = v.X(5), v.Y(entry)
            x1, y1 = v.X(INFO["exit_i"]), v.Y(INFO["exit"])
            cv.line(
                [(x0, y0), (x0 + (x1 - x0) * gd, y0 + (y1 - y0) * gd)], GREEN, 0.75, 1.2
            )
            a, dy = rise(now, T("c10", 0.6))
            label(
                cv,
                (x0 + x1) / 2,
                v.Y(60.0) + dy,
                "THE FIRST MOVE, HELD ALL DAY",
                a,
                GREEN,
                5.2,
                anchor="ms",
                tracking=1.4,
                key="b",
            )
        a = fade_in(now, T("c04", 0.0), 0.5)
        label(
            cv,
            L,
            614,
            "EXAMPLE DAY · NOT A REAL TRADE",
            a,
            GREY,
            4.6,
            tracking=1.4,
        )
        # headline: the rule, one step at a time, as it is spoken
        label(
            cv,
            L,
            158 + rise(now, T("c04", -0.2))[1],
            "THE RULE · FIXED BEFORE ANY TESTING",
            rise(now, T("c04", -0.2))[0],
            GREY,
            5.4,
            tracking=2.0,
        )
        for k, (cid, text) in enumerate(STEPS):
            t0 = T(cid, -0.05)
            t1 = T(STEPS[k + 1][0], -0.3) if k + 1 < len(STEPS) else 1e9
            a, dy = rise(now, t0)
            a *= out_of(now, t1, 0.25)
            if a > 0:
                cv.text(L, 186 + dy, text, "xb", HEAD_SIZE, WHITE, a)


# =========================================================================================
# 3. The drift (P808, measured) and 4. the costs (P912 repaired, assumed cost scenarios)
# =========================================================================================

DRIFT_BIG = (L, 262.0, R, 560.0)
DRIFT_THUMB = (L, 250.0, 211.0, 318.0)
BP_MAX = 12.0


def drift_chart(
    cv: Canvas,
    now: float,
    box: tuple[float, float, float, float],
    t0: float,
    dur: float,
    a_all: float,
    small: float,
) -> tuple[float, float]:
    """P808's profile: mean drift (bp) in the opening direction at 17 horizons, with
    its 95% interval. x is minutes after the 09:35 entry; returns the close point."""
    rows = series("p808_profile")["rows"]
    x0, y0, x1, y1 = box
    bars = [r["bar"] for r in rows]
    span = max(bars)

    def X(b: float) -> float:  # noqa: N802
        return x0 + (b / span) * (x1 - x0)

    def Y(bp: float) -> float:  # noqa: N802
        return y1 - (bp / BP_MAX) * (y1 - y0)

    g = ease_in_out(ramp(now, t0, dur))
    a = a_all
    cv.line([(x0, Y(0)), (x1, Y(0))], GREY, 0.45 * a, 0.6)
    if small < 0.5:
        label(
            cv,
            x0,
            Y(0) + 11,
            E["rule_entry_12h"],
            a * (1 - 2 * small),
            GREY,
            4.6,
            tracking=1.2,
        )
        label(
            cv,
            x1,
            Y(0) + 11,
            "THE CLOSE",
            a * (1 - 2 * small),
            GREY,
            4.6,
            anchor="rs",
            tracking=1.2,
        )
        label(
            cv,
            x0,
            y0 - 6,
            f"AVERAGE MOVE IN THE FIRST DIRECTION, CENTS PER {E['usd_100']} · SHADED: LIKELY RANGE",
            a * (1 - 2 * small),
            GREY,
            4.6,
            tracking=1.2,
        )
    upto = g * span
    pts = [(0.0, 0.0, 0.0, 0.0)] + [
        (float(r["bar"]), r["mean"], r["ci95"][0], r["ci95"][1]) for r in rows
    ]
    vis = [p for p in pts if p[0] <= upto]
    if len(vis) < len(pts) and g > 0:
        nxt = pts[len(vis)]
        prv = vis[-1]
        u = (upto - prv[0]) / (nxt[0] - prv[0])
        vis.append(tuple(pv + (nv - pv) * u for pv, nv in zip(prv, nxt, strict=True)))
    if len(vis) >= 2:
        k = cv.k
        poly = [(X(p[0]) * k, Y(p[3]) * k) for p in vis] + [
            (X(p[0]) * k, Y(p[2]) * k) for p in reversed(vis)
        ]
        cv.d.polygon(poly, fill=cv.c(LEVEL, 0.15 * a))
        cv.line(
            [(X(p[0]), Y(p[1])) for p in vis], WHITE, 0.95 * a, 1.0 + 0.2 * (1 - small)
        )
    for r in rows:
        if r["bar"] <= upto:
            cv.dot(
                X(r["bar"]),
                Y(r["mean"]),
                1.5 - 0.6 * small,
                WHITE,
                a,
            )
    last = rows[-1]
    return X(last["bar"]), Y(last["mean"])


PER_100 = f"¢ PER {E['usd_100']}"
COST_ROWS = [  # (claim for the value, name, assumed cost: cents per $100 traded, round trip)
    ("usd_gross", "BEFORE COSTS", ""),
    ("usd_opt", "LOW COSTS", f"{E['cost_opt_rt']}{PER_100}"),
    ("usd_base", "NORMAL COSTS", f"{E['cost_base_rt']}{PER_100} + EXTRA AT SAFETY EXITS"),
    (
        "usd_cons",
        "HIGH COSTS",
        f"{E['cost_cons_us500']}/{E['cost_cons_us100']}{PER_100} + MORE AT EXITS",
    ),
]
COST_Y = [356.0, 396.0, 436.0, 476.0]
TRACK_X1 = 371.0
VAL_X = 397.0


def cost_layout(
    cv: Canvas, now: float, T, settled: bool, a_all: float = 1.0  # noqa: N803
) -> None:
    """The shared layout of scenes 3 and 4: the drift as a thumbnail, the trade's
    sample, and one bar per cost scenario (episode 01's model-bar rows)."""
    old = cv.alpha
    cv.alpha *= a_all
    S = (lambda cid, off=0.0: -1e9) if settled else T  # noqa: N806 (a clock, like T)
    a, dy = rise(now, S("c13", 0.1))
    label(cv, L, 244 + dy, "THE AVERAGE MOVE", a, GREY, 4.8, tracking=1.6)
    label(cv, 240, 262 + dy, "AS A TRADE", a, GREY, 5.4, tracking=2.0)
    cv.text(240, 286 + dy, "US STOCK INDEXES", "b", 10.5, WHITE, a, tracking=1.4)
    label(
        cv,
        240,
        300 + dy,
        f"{E['dv_n']} TEST TRADES ON PAST DATA · {E['first_year']}–{E['dv_last_year']}",
        a,
        GREY,
        5.0,
        tracking=1.5,
    )
    label(
        cv,
        240,
        311 + dy,
        f"AVERAGE RESULT PER TRADE · EACH ONE RISKING {E['stake_usd']}",
        a,
        GREY,
        5.0,
        tracking=1.5,
    )
    gross = E.value("usd_gross")
    size = fit(cv, "+0.069R", "xb", 82)
    starts = [S("c13", 0.4), S("c14", 0.0), S("c14", 0.45), S("c14", 1.5)]
    for (cid, name, cost), y, t0 in zip(COST_ROWS, COST_Y, starts, strict=True):
        a, dy = rise(now, t0)
        if a <= 0:
            continue
        hi = cid == "usd_base"
        label(
            cv,
            L,
            y + dy,
            name,
            a,
            WHITE if hi or cid == "usd_gross" else GREY,
            7.0,
            tracking=2.4,
            key="b" if hi else "sb",
        )
        label(cv, TRACK_X1, y + dy, cost, a, GREY, 4.8, anchor="rs", tracking=1.2)
        cv.rect(L, y + 6, TRACK_X1, y + 14, DARK_TRACK, a)
        w = (TRACK_X1 - L) * E.value(cid) / gross
        # the first bar grows with its counter, through the line that names it
        grow = 1.6 if cid == "usd_gross" else 0.6
        gb = 1.0 if settled else ease_in_out(ramp(now, t0 + 0.1, grow))
        cv.rect(
            L,
            y + 6,
            L + w * gb,
            y + 14,
            GREEN if hi else BAR_FILL,
            a * (0.95 if hi else 0.8),
        )
        if cid == "usd_gross" and gb >= 1:
            # hold sheen: a slow light sweep keeps the hold alive while the line is
            # spoken (motion design, not data; episode 01's hold shimmer)
            xs = L - 20 + ((now - t0) * 120.0) % (w + 40)
            x0s, x1s = max(L, xs - 13), min(L + w, xs + 13)
            if x1s > x0s:
                cv.rect(x0s, y + 6, x1s, y + 14, WHITE, 0.22 * a)
        if cid != "usd_gross" and gb > 0:  # what the costs took, in red
            cv.rect(
                L + w,
                y + 6,
                L + (TRACK_X1 - L),
                y + 14,
                RED,
                0.28 * a * fade_in(now, t0 + 0.5, 0.4),
            )
        if cid == "usd_gross" and not settled:
            p = ease_in_out(ramp(now, t0 + 0.1, grow))
            txt = E[cid] if p >= 1 else f"${gross * p:.0f}"
        else:
            txt = E[cid]
        cv.text(
            VAL_X,
            y + 14 + dy,
            txt,
            "xb",
            size,
            WHITE if (hi or cid == "usd_gross") else GREY,
            a,
        )
    cv.alpha = old


@dataclass
class Drift:
    key: str = "drift"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        shrink = ease_in_out(ramp(now, T("c13", -0.1), 0.6))
        box = tuple(
            b + (s - b) * shrink for b, s in zip(DRIFT_BIG, DRIFT_THUMB, strict=True)
        )
        xc, yc = drift_chart(cv, now, box, T("c11", 0.15), 2.3, 1.0, shrink)
        out = out_of(now, T("c13", -0.2), 0.4)
        a, dy = rise(now, T("c11", 0.0))
        cv.text(L, 177 + dy, "THE MOVE", "xb", HEAD_SIZE, WHITE, a * out)
        a, dy = rise(now, T("c11", 0.4))
        cv.text(
            L,
            177 + HEAD_SIZE * 1.16 + dy,
            "KEPT GOING.",
            "xb",
            HEAD_SIZE,
            WHITE,
            a * out,
        )
        meta(
            cv,
            now,
            T("c11", 0.2),
            f"{E['p808_instrument']} · {E['p808_years']}",
            out,
        )
        a, dy = rise(now, T("c11", 0.2))
        label(
            cv,
            R,
            184 + dy,
            f"{E['p808_sessions']} DAYS",
            a * out,
            GREY,
            5.0,
            anchor="rs",
            tracking=1.6,
        )
        # the close: about 5 cents per $100 (+5.3 bp)
        if now >= T("c12", 0.0):
            ch.ring(cv, xc, yc, now, T("c12", 0.05), GREEN, out, r=4.5)
            a, dy = rise(now, T("c12", 0.1))
            size = fit(cv, "+5.3 BP", "xb", 120)
            yl = 300.0
            cv.text(
                R,
                yl + dy,
                E["drift_cents"],
                "xb",
                size,
                WHITE,
                a * out,
                anchor="rs",
                tracking=-0.4,
            )
            a, dy = rise(now, T("c12", 0.7))
            label(
                cv,
                R,
                yl + 11 + dy,
                f"PER {E['usd_100']}, BY THE CLOSE",
                a * out,
                GREY,
                5.0,
                anchor="rs",
                tracking=1.6,
            )
            label(
                cv,
                R,
                yl + 20 + dy,
                "ON AVERAGE · SMALL",
                a * out,
                GREEN,
                4.6,
                anchor="rs",
                tracking=1.2,
                key="b",
            )
            g = ease_out(ramp(now, T("c12", 0.3), 0.4))
            cv.line(
                [(xc, yc - 6), (xc, yc - 6 - (yc - 6 - (yl + 26)) * g)],
                GREEN,
                0.5 * out,
                0.6,
            )
        if now >= T("c13", -0.3):
            cost_layout(cv, now, T, settled=False)


@dataclass
class Costs:
    key: str = "costs"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        drift_chart(cv, now, DRIFT_THUMB, -1e9, 1.0, 1.0, 1.0)
        cost_layout(cv, now, T, settled=False)
        # break-even on a cost ruler: cents per $100 traded, round trip (= bp)
        ax0, ax1, ay = L, R, 556.0
        bp_max = 4.0

        def X(bp: float) -> float:  # noqa: N802
            return ax0 + bp / bp_max * (ax1 - ax0)

        a = fade_in(now, T("c15", -0.1), 0.4)
        g = ease_out(ramp(now, T("c15", -0.1), 0.6))
        label(cv, L, 520, f"COST PER TRADE · CENTS PER {E['usd_100']} TRADED", a, GREY, 4.8, tracking=1.4)
        cv.line([(ax0, ay), (ax0 + (ax1 - ax0) * g, ay)], GREY, 0.5 * a, 0.6)
        label(cv, ax0, ay + 11, "0", a, GREY, 4.6, tracking=1.0)
        be = E.value("breakeven_bp")
        xb = X(be)
        gz = ease_out(ramp(now, T("c15", 0.4), 0.5))
        # on "wipe it out" the two zones rise into bands and say what they mean
        gh = ease_out(ramp(now, T("c15", 1.7), 0.45))
        top = ay - 7 - 30 * gh
        cv.rect(ax0, top, ax0 + (xb - ax0) * gz, ay - 1, GREEN, (0.16 + 0.06 * gh) * a)
        cv.rect(xb, top, xb + (ax1 - xb) * gz, ay - 1, RED, (0.16 + 0.10 * gh) * a)
        az, dz = rise(now, T("c15", 1.95))
        label(cv, ax0 + 5, ay - 12 + dz, "STILL AHEAD", az, GREEN, 5.4, tracking=1.6, key="b")
        label(
            cv, ax1 - 4, ay - 12 + dz, "WIPED OUT", az, RED, 5.4, anchor="rs", tracking=1.2, key="b"
        )
        for cid, tag in (
            ("cost_opt_rt", "LOW"),
            ("cost_base_rt", "NORMAL"),
            ("cost_cons_us500", "HIGH"),
        ):
            x = X(E.value(cid))
            ta = fade_in(now, T("c15", 0.2), 0.3)
            cv.line([(x, ay - 3), (x, ay + 3)], WHITE, 0.8 * ta, 0.7)
            label(cv, x, ay + 11, f"{E[cid]}¢", ta, WHITE, 4.6, anchor="ms", tracking=1.0)
            label(cv, x, ay + 19, tag, ta, GREY, 3.9, anchor="ms", tracking=1.0)
        x2 = X(E.value("cost_cons_us100"))
        cv.line(
            [(x2, ay - 3), (x2, ay + 3)],
            WHITE,
            0.8 * fade_in(now, T("c15", 0.2), 0.3),
            0.7,
        )
        label(
            cv,
            x2,
            ay + 11,
            f"{E['cost_cons_us100']}¢",
            fade_in(now, T("c15", 0.2), 0.3),
            WHITE,
            4.6,
            anchor="ms",
            tracking=1.0,
        )
        if now >= T("c15", 0.5):
            gl = ease_out(ramp(now, T("c15", 0.5), 0.4))
            cv.line([(xb, ay + 3), (xb, ay - 3 - 26 * gl)], GREEN, 1.0, 1.0)
            ch.ring(cv, xb, ay - 31, now, T("c15", 0.9), GREEN, 1.0, r=3.0)
            a2, dy = rise(now, T("c15", 0.8))
            label(
                cv,
                xb - 6,
                ay - 26 + dy,
                f"BREAK-EVEN {E['be_cents']}",
                a2,
                GREEN,
                5.4,
                anchor="rs",
                tracking=1.6,
                key="b",
            )
        # the broker's real cost: never measured, so it never settles
        if now >= T("c16", 0.0):
            u = now - T("c16", 0.0)
            pos = (
                1.6
                + 1.25 * np.sin(2.1 * u) * np.exp(-0.15 * u)
                + 0.35 * np.sin(5.3 * u + 1.0)
            )
            x = X(float(np.clip(pos, 0.15, 3.85)))
            a3 = fade_in(now, T("c16", 0.0), 0.3)
            cv.rect(x - 0.9, ay - 15, x + 0.9, ay + 1, WHITE, a3)
            label(cv, x, ay - 18, "?", a3, WHITE, 7.0, anchor="ms", key="b")
            a4, dy = rise(now, T("c16", 0.6))
            label(
                cv,
                R,
                520 + dy,
                "OUR BROKER'S REAL COST: NOT MEASURED",
                a4,
                RED,
                4.8,
                anchor="rs",
                tracking=1.2,
                key="b",
            )


__all__ = [
    "Costs",
    "Drift",
    "ResearchLog",
    "TheRule",
    "headline2",
    "meta",
    "out_of",
    "triangle",
]
