"""Reference S03-S08 and Aurum's end card, against the reference clock.

Layouts are the reference's, measured from full-resolution frames (positions
in its 576x1024 px). Text sizes are fitted to the reference's measured
widths where the wording is the same, and kept at the same size where Aurum's
wording differs. Charts are illustrative paths (seeded), labelled as such.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import chart as ch
from .core import (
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
from .scenes import CLOSE, L, Mapper, Opening, R, label, rise

DARK_TRACK = "#262B33"
BAR_FILL = "#9EA4AC"


def fit(cv: Canvas, text: str, key: str, width: float, tracking: float = 0.0) -> float:
    """Font size at which `text` measures `width` reference px."""
    base = cv.measure(text, key, 20.0, tracking)
    return 20.0 * width / base


# --- reusable pieces -----------------------------------------------------------------------


def one_sweep_series(t: float) -> ch.Series:
    s = ch.Series(CLOSE)
    s.times = [t] * len(CLOSE)
    return s


THUMB = ch.View(L, 242, 211, 318, -1.0, 35.0, -10.0, 125.0)
BIG = ch.View(L, 300, R, 600, -1.0, 35.0, -10.0, 125.0)

STRIP_RNG = np.random.default_rng(1694)
STRIP = np.clip(
    STRIP_RNG.gamma(1.6, 1.0, 1694) / 6.0, 0.08, 1.0
)  # one bar per trading day (illustrative heights)

MODELS = [  # (letter, name, trades, net expectancy R) - QuantLab's figures, as shown in the reference
    ("A", "BET ON A TURN BACK", 1351, -0.069),
    ("B", "BET ON A BREAK THROUGH", 862, -0.078),
    ("C", "TURN BACK + EXTRA CHECK", 745, -0.052),
]
def usd(er: float) -> str:
    """QuantLab's R per trade, shown as dollars on a trade risking $1,000 (1R)."""
    return ("−" if er < 0 else "+") + f"${abs(er) * 1000:.0f}"


ROWS_Y = [401.0, 448.0, 495.0]  # label baselines; bars sit 12 px below
TRACK_X1 = 371.0


def headline(
    cv: Canvas,
    lines: list[tuple[str, float]],
    now: float,
    size: float,
    out: float = 1.0,
) -> None:
    y = 175.0
    for text, t0 in lines:
        a, dy = rise(now, t0)
        cv.text(L, y + dy, text, "xb", size, WHITE, a * out)
        y += size * 1.16


def trade_layout(
    cv: Canvas, now: float, K: Mapper, settled: bool, a_all: float = 1.0
) -> None:
    """The S04 layout: headline, one-sweep thumbnail, day strip, three model bars."""
    size = fit(cv, "BUT WHAT HAPPENS", "xb", 242.0)
    T = (
        (lambda t: -1e9) if settled else K
    )
    headline(
        cv,
        [("WHAT HAPPENS", T(20.5)), ("WHEN YOU TRADE IT?", T(21.0))],
        now,
        size,
        a_all,
    )
    a, dy = rise(now, T(21.1))
    label(cv, L, 236 + dy, "ONE CROSSING", a * a_all, GREY, 5.6, tracking=2.0)
    # big chart shrinks into the thumbnail (reference pull-out 20.4-21.0)
    g = 1.0 if settled else ease_in_out(ramp(now, K(21.0), K(21.45) - K(21.0)))
    v = ch.lerp_view(BIG, THUMB, g)
    old = cv.alpha
    cv.alpha *= a_all
    ch.draw(
        cv,
        one_sweep_series(-1e9),
        v,
        now,
        1.0,
        develop=0,
        body=0.62,
        wick_w=0.5 + 0.6 * (1 - g),
        bull_fill=0.12,
        fade_in=0,
    )
    # the strip: one thin bar per trading day, drawn left to right
    p = 1.0 if settled else ease_in_out(ramp(now, K(22.0), K(23.5) - K(22.0)))
    n = int(len(STRIP) * p)
    if n:
        xs = np.linspace(L, R, len(STRIP))
        # a slow travelling shimmer keeps the hold alive, as motion design, not data
        live = 1 + 0.16 * np.sin(2 * np.pi * (0.32 * now - xs / 140.0))
        for x, h, lv in zip(xs[:n], STRIP[:n], live[:n], strict=True):
            cv.line([(x, 352.0), (x, 352.0 - 18.0 * h * lv)], LEVEL, 0.85, 0.34)
    # model bars
    for (letter, name, trades, _), y, t0 in zip(
        MODELS, ROWS_Y, (25.0, 29.0, 30.0), strict=True
    ):
        a, dy = rise(now, T(t0 - 0.15))
        label(cv, L, y + dy, letter, a, GREEN, 7.0, tracking=1.0, key="b")
        label(cv, L + 12, y + dy, name, a, WHITE, 7.0, tracking=2.4)
        label(
            cv,
            TRACK_X1,
            y + dy,
            f"{trades:,} TRADES",
            a,
            GREY,
            5.6,
            anchor="rs",
            tracking=1.8,
        )
        cv.rect(L, y + 6, TRACK_X1, y + 14, DARK_TRACK, a)
        w = (TRACK_X1 - L) * trades / MODELS[0][2]
        gb = 1.0 if settled else ease_out(ramp(now, K(t0), 0.55))
        cv.rect(L, y + 6, L + w * gb, y + 14, BAR_FILL, a * 0.85)
    cv.alpha = old


# --- S03: the yearly grid --------------------------------------------------------------------


def mini_day(seed: int, side: str) -> tuple[list[ch.Candle], int]:
    rng = np.random.default_rng(seed)
    n = 118
    k = int(rng.integers(20, 98))  # where the excursion happens
    target = 104.0 if side == "h" else -4.0
    near, back = (84.0, 66.0) if side == "h" else (16.0, 34.0)
    others = [int(x) for x in rng.integers(1, n - 1, 6) if abs(int(x) - k) > 12]
    pts = sorted({0, n - 1, *others})
    way = sorted(
        [(i, float(rng.uniform(22, 78))) for i in pts]
        + [(k - 9, near), (k, target), (k + 9, back)]
    )
    bars = ch.candles(
        ch.path(way, seed=seed, vol=2.6),
        seed=seed,
        wick=2.6,
        body_noise=1.6,
        overrides={k: ({"h": 113.0} if side == "h" else {"l": -13.0})},
    )
    return bars, k


PANELS = [  # (x0, x1, row) measured: three columns, two rows
    (52.0, 190.0, 0),
    (210.0, 348.0, 0),
    (366.0, 505.0, 0),
    (52.0, 190.0, 1),
    (210.0, 348.0, 1),
    (366.0, 505.0, 1),
]
ROW_LINES = [
    (317.0, 392.0, 424.0),
    (472.0, 539.0, 573.0),
]  # top line, bottom line, label baseline
PANEL_T = [11.67, 12.00, 12.40, 13.00, 13.40, 14.00]
PANEL_SIDE = ["h", "l", "h", "l", "h", "l"]
MINI = [mini_day(500 + i, s) for i, s in enumerate(PANEL_SIDE)]


@dataclass
class YearGrid:
    ref_in: float = 11.30
    ref_out: float = 17.20  # the promotional box starts here; the cut follows

    def draw(self, cv: Canvas, now: float, K: Mapper) -> None:  # noqa: N803
        for (x0, x1, row), t0, side, (bars, k) in zip(
            PANELS, PANEL_T, PANEL_SIDE, MINI, strict=True
        ):
            top, bot, lab = ROW_LINES[row]
            # map PDL (0) to the bottom line and PDH (100) to the top line
            per = (bot - top) / 100
            v = ch.View(
                x0, top - 25, x1, bot + 25, -1, len(bars), -25 / per, 100 + 25 / per
            )
            a = fade_in(now, K(t0), 0.25)
            cv.line([(x0, top), (x1, top)], LEVEL, 0.9 * a, 0.7)
            cv.line([(x0, bot), (x1, bot)], LEVEL, 0.9 * a, 0.7)
            s = ch.Series(bars)
            s.schedule(0, len(bars) - 1, K(t0), K(t0) + 0.5)
            ch.draw(
                cv,
                s,
                v,
                now,
                1.0,
                develop=0.04,
                body=0.72,
                wick_w=0.5,
                bull_fill=0.25,
                fade_in=0.04,
            )
            if now >= s.times[k]:
                bar = bars[k]
                y = v.Y(bar.h) - 6 if side == "h" else v.Y(bar.l) + 6
                ch.ring(cv, v.X(k), y, now, s.times[k], GREEN, 1.0, r=3.2)
            a2, dy = rise(now, K(t0) + 0.3)
            label(
                cv,
                x0,
                lab + dy,
                f"EX. {PANELS.index((x0, x1, row)) + 1:02d}",
                a2,
                GREY,
                4.8,
                tracking=1.6,
            )
            label(
                cv,
                x1,
                lab + dy,
                "HIGH CROSSED" if side == "h" else "LOW CROSSED",
                a2,
                GREEN,
                4.8,
                anchor="rs",
                tracking=1.6,
                key="b",
            )
        # 85% counter, fitted like the 92.1% one (25% at 13.0, 82% at 13.5, 85% at 14.0)
        if now >= K(12.95):
            p = ease_out(ramp(now, K(12.95), 1.05))
            cv.text(
                L,
                204,
                f"{85 * p:.0f}%",
                "xb",
                60.0,
                WHITE,
                fade_in(now, K(12.95), 0.35),
                tracking=-1.0,
            )
            a, dy = rise(now, K(14.3))
            label(cv, L, 221 + dy, "OF DAYS: AT LEAST", a, GREY, 5.6, tracking=2.0)
            label(cv, L, 231 + dy, "HIGH OR LOW CROSSED", a, GREY, 5.6, tracking=2.0)
        a, dy = rise(now, K(15.5))
        cv.line(
            [(253, 160), (253, 160 + 76 * ease_out(ramp(now, K(15.5), 0.4)))],
            GREY,
            0.35 * a,
            0.6,
        )
        cv.text(
            282,
            196 + dy,
            "92.1%",
            "xb",
            fit(cv, "92.1%", "xb", 104),
            WHITE,
            a,
            tracking=-0.5,
        )
        label(cv, 282, 221 + dy, "CAME BACK INSIDE", a, GREY, 5.6, tracking=2.0)
        a, dy = rise(now, K(15.0))
        cv.text(
            L,
            626 + dy,
            "LOOKS LIKE EASY MONEY…",
            "xb",
            fit(cv, "LOOKS LIKE EASY MONEY…", "xb", 400),
            WHITE,
            a,
        )


# --- S04-S06 ----------------------------------------------------------------------------------


@dataclass
class TradeIt:
    ref_in: float = 20.40
    ref_out: float = 33.10

    def draw(self, cv: Canvas, now: float, K: Mapper) -> None:  # noqa: N803
        trade_layout(cv, now, K, settled=False)


@dataclass
class CoinFlip:
    ref_in: float = 33.00
    ref_out: float = 38.60

    def draw(self, cv: Canvas, now: float, K: Mapper) -> None:  # noqa: N803
        a, dy = rise(now, K(33.3))
        label(cv, L, 158 + dy, "HOW OFTEN IT CAME BACK", a, GREY, 5.4, tracking=2.0)
        cv.text(
            L,
            185 + dy,
            "92.1%",
            "xb",
            fit(cv, "92.1%", "xb", 69),
            WHITE,
            a,
            tracking=-0.4,
        )
        old = cv.alpha
        cv.alpha *= a
        ch.draw(
            cv,
            one_sweep_series(-1e9),
            ch.View(L, 240, 190, 296, -1, 35, -10, 125),
            now,
            1.0,
            develop=0,
            body=0.62,
            wick_w=0.5,
            bull_fill=0.12,
            fade_in=0,
        )
        cv.alpha = old
        label(cv, L, 312 + dy, "AFTER THE RECLAIM", a, GREY, 5.4, tracking=2.0)
        # 0 - 50 - 100 % axis with a marker that wobbles like a coin, then settles at 50%
        a2 = fade_in(now, K(33.6), 0.3)
        cv.line([(L, 452), (R, 452)], GREY, 0.45 * a2, 0.6)
        for frac, txt in ((0.0, "0%"), (0.5, "50%"), (1.0, "100%")):
            x = L + (R - L) * frac
            label(
                cv,
                x,
                466,
                txt,
                a2,
                GREY,
                5.0,
                anchor={0.0: "ls", 0.5: "ms", 1.0: "rs"}[frac],
                tracking=1.2,
            )
        u = ramp(now, K(33.7), K(35.1) - K(33.7))
        pos = 0.5 + 0.38 * np.exp(-4.2 * u) * np.cos(7.5 * u + np.pi) if u < 1 else 0.5
        x = L + (R - L) * float(pos)
        cv.rect(x - 0.9, 444, x + 0.9, 460, WHITE, a2)
        a3, dy3 = rise(now, K(35.5))
        label(
            cv,
            L,
            511 + dy3,
            "A COIN FLIP",
            a3,
            WHITE,
            fit(cv, "BASICALLY A COIN FLIP", "b", 265, 2.6),
            tracking=2.6,
            key="b",
        )
        a4 = fade_in(now, K(36.6), 0.45)
        cv.text(
            L,
            378,
            "49–51%",
            "xb",
            fit(cv, "49–51%", "xb", 253),
            WHITE,
            a4,
            tracking=-0.8,
        )
        a5, dy5 = rise(now, K(37.4))
        label(cv, L, 411 + dy5, "WHICH WAY IT WENT NEXT", a5, GREY, 5.6, tracking=2.0)


@dataclass
class NetExpectancy:
    ref_in: float = 38.60
    ref_out: float = 43.20

    def draw(self, cv: Canvas, now: float, K: Mapper) -> None:  # noqa: N803
        out = 1 - ease_in_out(ramp(now, K(42.45), K(43.4) - K(42.45)))
        trade_layout(cv, now, K, settled=True, a_all=out)
        a, dy = rise(now, K(39.5))
        label(
            cv,
            R,
            372 + dy,
            "AVERAGE PER TRADE",
            a * out,
            GREY,
            5.0,
            anchor="rs",
            tracking=1.8,
        )
        label(
            cv,
            R,
            382 + dy,
            "RISKING $1,000, AFTER COSTS",
            a * out,
            GREY,
            5.0,
            anchor="rs",
            tracking=1.8,
        )
        size = fit(cv, "−0.069R", "xb", 82)
        for (_, _, _, er), y, t0 in zip(
            MODELS, ROWS_Y, (40.0, 40.5, 41.0), strict=True
        ):
            a, dy = rise(now, K(t0))
            cv.text(
                397,
                y + 13 + dy,
                usd(er),
                "xb",
                size,
                WHITE,
                a * out,
            )
        a, dy = rise(now, K(41.5))
        label(
            cv,
            L,
            551 + dy,
            "BAR LENGTH = NUMBER OF TRADES",
            a * out,
            GREY,
            4.8,
            tracking=1.6,
        )


# --- S07 ---------------------------------------------------------------------------------------

BG_WAY = [
    (0, 40),
    (25, 95),
    (40, 20),
    (60, 70),
    (78, 115),
    (95, 45),
    (120, 80),
    (140, 60),
    (160, 90),
]
BG_BARS = ch.candles(
    ch.path(BG_WAY, seed=77, vol=3.0), seed=77, wick=2.2, body_noise=0.8
)


def background_chart(cv: Canvas, now: float, t0: float, t1: float, a: float) -> None:
    """The reference's faint, slowly drifting large chart behind S07/S08."""
    u = ramp(now, t0, max(0.1, t1 - t0))
    v = ch.View(L - 30, 250, R + 30, 560, -2 + 25 * u, 85 + 25 * u, -20, 140)
    s = ch.Series(BG_BARS)
    s.times = [-1e9] * len(BG_BARS)
    ch.draw(cv, s, v, now, a, develop=0, body=0.58, wick_w=0.5, fade_in=0)


PANEL_L = ch.candles(
    ch.path(
        [
            (0, 30),
            (8, 55),
            (14, 80),
            (18, 100),
            (19, 104),
            (22, 82),
            (26, 70),
            (30, 88),
        ],
        seed=91,
        vol=3.0,
    ),
    seed=91,
    wick=2.0,
    body_noise=0.6,
    overrides={19: {"h": 112}},
)
PANEL_R = ch.candles(
    ch.path(
        [(0, 35), (8, 50), (14, 78), (18, 100), (19, 104), (24, 70), (30, 25)],
        seed=92,
        vol=3.0,
    ),
    seed=92,
    wick=2.0,
    body_noise=0.6,
    overrides={19: {"h": 112}},
)


@dataclass
class Special:
    ref_in: float = 42.60
    ref_out: float = 53.40

    def draw(self, cv: Canvas, now: float, K: Mapper) -> None:  # noqa: N803
        # push-in: the thumbnail grows into the faint background chart (42.4-43.5)
        g = ease_in_out(ramp(now, K(42.45), K(43.5) - K(42.45)))
        if g < 1:
            old = cv.alpha
            cv.alpha *= 1 - g
            ch.draw(
                cv,
                one_sweep_series(-1e9),
                ch.lerp_view(THUMB, BIG, g),
                now,
                1.0,
                develop=0,
                body=0.62,
                wick_w=0.8,
                fade_in=0,
            )
            cv.alpha = old
        background_chart(cv, now, K(43.5), K(53.4), 0.22 * g)
        size = fit(cv, "BUT WHAT HAPPENS", "xb", 242.0)
        headline(
            cv, [("ARE YESTERDAY'S LEVELS", K(44.5)), ("ACTUALLY SPECIAL?", K(45.0))], now, size
        )
        # the two panels
        for x0, x1, bars, lvl_col, title, tag, t0 in (
            (L, 251.0, PANEL_L, LEVEL, "YESTERDAY'S HIGH / LOW", "PDH", 47.0),
            (282.0, 482.0, PANEL_R, GREY, "AN ORDINARY PRICE LEVEL", "CONTROL", 48.0),
        ):
            a, dy = rise(now, K(t0))
            label(
                cv,
                x0,
                246 + dy,
                title,
                a,
                GREEN if tag == "PDH" else WHITE,
                5.8,
                tracking=2.0,
                key="b",
            )
            per = (400 - 296) / 100
            v = ch.View(
                x0,
                270,
                x1,
                420,
                -1,
                31,
                100 - (420 - 296) / per,
                100 + (296 - 270) / per,
            )
            y = ch.level(cv, v, 100, lvl_col, now, K(t0), 0.95, wipe=0.5)
            label(
                cv,
                x0,
                y - 5 + dy,
                tag,
                a,
                GREEN if tag == "PDH" else WHITE,
                5.4,
                tracking=1.8,
                key="b",
            )
            s = ch.Series(bars)
            s.schedule(0, len(bars) - 1, K(t0) + 0.1, K(t0) + 1.0)
            ch.draw(
                cv, s, v, now, 1.0, develop=0.06, body=0.62, wick_w=0.8, bull_fill=0.12
            )
            if now >= s.times[19]:
                ch.ring(
                    cv,
                    v.X(19),
                    v.Y(bars[19].h) - 7,
                    now,
                    s.times[19],
                    WHITE,
                    1.0,
                    r=4.2,
                )
        a, dy = rise(now, K(49.5))
        label(
            cv,
            L,
            490 + dy,
            "SAME DISTANCE, SAME CONDITIONS",
            a,
            GREY,
            5.0,
            tracking=1.8,
        )
        label(
            cv,
            290,
            450 + dy,
            "« ARTIFICIAL LEVEL · ILLUSTRATIVE",
            a,
            GREY,
            4.8,
            tracking=1.6,
        )
        size2 = fit(cv, "NO SIGNIFICANT", "xb", 328)
        a, dy = rise(now, K(51.0))
        cv.text(L, 552 + dy, "NO REAL", "xb", size2, WHITE, a)
        a, dy = rise(now, K(51.5))
        cv.text(L, 552 + size2 * 1.12 + dy, "ADVANTAGE", "xb", size2, WHITE, a)
        a, dy = rise(now, K(52.0))
        label(cv, 330, 600 + dy, "NO STRATEGY CLEARLY", a, GREY, 5.0, tracking=1.8)
        label(cv, 330, 610 + dy, "BEAT THE ORDINARY LEVELS", a, GREY, 5.0, tracking=1.8)


# --- S08 ---------------------------------------------------------------------------------------


@dataclass
class Verdict:
    ref_in: float = 53.40
    ref_out: float = 61.00

    def draw(self, cv: Canvas, now: float, K: Mapper) -> None:  # noqa: N803
        background_chart(cv, now, K(43.5), K(61.0), 0.20)
        a, dy = rise(now, K(53.9))
        label(cv, L, 160 + dy, "CROSSING YESTERDAY'S HIGH OR LOW", a, GREY, 5.4, tracking=2.0)
        cv.text(
            L,
            222 + dy,
            "92.1%",
            "xb",
            fit(cv, "92.1%", "xb", 155),
            WHITE,
            a,
            tracking=-0.8,
        )
        label(cv, L, 242 + dy, "CAME BACK INSIDE", a, GREY, 5.4, tracking=2.0)
        cv.line([(L, 265), (R, 265)], GREY, 0.18 * a, 0.5)
        q = fit(cv, "RECLAIM?", "xb", 152)
        a, dy = rise(now, K(55.5))
        cv.text(L, 305 + dy, "BACK?", "xb", q, GREY, a)
        a, dy = rise(now, K(56.0))
        cv.text(282, 305 + dy, "YES.", "xb", q, GREEN, a)
        a, dy = rise(now, K(57.5))
        cv.text(L, 344 + dy, "PAYS?", "xb", q, GREY, a)
        a, dy = rise(now, K(58.0))
        cv.text(282, 344 + dy, "NO.", "xb", q, RED, a)
        a, dy = rise(now, K(56.5))
        cv.line([(L, 374), (R, 374)], GREY, 0.18 * a, 0.5)
        cv.text(
            L,
            410 + dy,
            "49–51%",
            "xb",
            fit(cv, "49–51%", "xb", 84),
            WHITE,
            a,
            tracking=-0.3,
        )
        label(cv, L, 426 + dy, "WHICH WAY NEXT, ONCE BACK", a, GREY, 4.8, tracking=1.8)
        for (letter, _, _, er), y in zip(MODELS, (396.0, 417.0, 438.0), strict=True):
            label(cv, 300, y + dy, letter, a, GREEN, 5.0, tracking=1.0, key="b")
            cv.text(312, y + dy, usd(er), "xb", 9.5, WHITE, a)
        label(
            cv, 300, 457 + dy, "PER $1,000 RISKED, AFTER COSTS", a, GREY, 4.6, tracking=1.6
        )
        cv.line([(L, 484), (R, 484)], GREY, 0.18 * a, 0.5)
        tsize = fit(cv, "HIGH RECLAIM RATE", "b", 248, 3.2)
        a, dy = rise(now, K(59.0))
        label(
            cv, L, 518 + dy, "COMES BACK OFTEN", a, WHITE, tsize, tracking=3.2, key="b"
        )
        a, dy = rise(now, K(59.5))
        cv.text(L + 1, 562 + dy, "≠", "xb", 24.0, GREEN, a)
        a, dy = rise(now, K(60.0))
        label(
            cv,
            L,
            590 + dy,
            "A WAY TO MAKE MONEY",
            a,
            WHITE,
            tsize,
            tracking=3.2,
            key="b",
        )


# --- Aurum end card (replaces the removed promotion) ---------------------------------------------


@dataclass
class EndCard:
    ref_in: float = 61.00
    ref_out: float = 61.00  # held to the end; see `end`

    def end(self, tl) -> float:
        return tl.duration + 1.0

    def draw(self, cv: Canvas, now: float, K: Mapper) -> None:  # noqa: N803
        background_chart(cv, now, K(43.5), K(61.0) + 6.0, 0.16)
        t0 = K(61.0)
        a, dy = rise(now, t0 + 0.15)
        g = ease_out(ramp(now, t0 + 0.1, 0.6))
        cv.rect(L, 318, L + 2.0, 318 + 62 * g, GREEN, a)
        label(cv, L + 14, 346 + dy, "AURUM", a, WHITE, 22.0, tracking=8.0, key="xb")
        label(cv, L + 15, 366 + dy, "QUANTITATIVE RESEARCH", a, GREY, 7.4, tracking=3.2)
        a2, dy2 = rise(now, t0 + 0.9)
        label(
            cv,
            L + 15,
            428 + dy2,
            "STUDY  ·  QUANTLAB",
            a2,
            WHITE,
            8.6,
            tracking=2.8,
            key="b",
        )
        label(
            cv,
            L + 15,
            444 + dy2,
            "NOT INDEPENDENTLY VERIFIED BY AURUM",
            a2,
            GREY,
            7.4,
            tracking=2.4,
        )
        label(
            cv,
            L + 15,
            458 + dy2,
            "CHARTS ARE ILLUSTRATIVE",
            a2,
            GREY,
            7.4,
            tracking=2.4,
        )


SCENES = [
    # (scene, dissolve in, dissolve out), final seconds; dissolves as measured (~0.4-0.6 s)
    (Opening(), 0.01, 0.40),
    (YearGrid(), 0.45, 0.45),
    (TradeIt(), 0.40, 0.40),
    (CoinFlip(), 0.40, 0.40),
    (NetExpectancy(), 0.40, 0.25),
    (Special(), 0.01, 0.45),
    (Verdict(), 0.45, 0.50),
    (EndCard(), 0.50, 0.01),
]
