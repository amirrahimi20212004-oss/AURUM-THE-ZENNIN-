"""Scenes 5-8 and the end card: results, luck, lessons, verdict.

Every chart here is drawn from committed backtest output (P912's repaired
trades and P911's random-direction null, recomputed exactly), not from an
illustration. Units are R per trade; nothing is converted to money.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from gsv import chart as ch
from gsv.core import (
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
from gsv.scenes import L, R, label, rise
from gsv.scenes2 import BAR_FILL, DARK_TRACK, background_chart, fit

from .data import E, series
from .scenes_a import HEAD_SIZE, meta, out_of

# =========================================================================================
# 5. The equity curve: every repaired trade, base costs, summed by date
# =========================================================================================


@lru_cache(maxsize=1)
def curve() -> dict:
    trades = series("trades_dv")["rows"] + series("trades_holdout")["rows"]
    by: dict[str, float] = {}
    for t in trades:
        by[t["date"]] = by.get(t["date"], 0.0) + t["r_base"]
    dates = sorted(by)
    cum = np.cumsum([by[d] for d in dates])
    first_ho = next(i for i, d in enumerate(dates) if d[:4] >= E["ho_first_year"])
    first_val = next(i for i, d in enumerate(dates) if d[:4] >= E["val_years"][:4])
    return {"dates": dates, "cum": cum, "first_ho": first_ho, "first_val": first_val}


CV_BOX = (L, 282.0, R, 548.0)


@dataclass
class Curve:
    key: str = "curve"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        c = curve()
        n = len(c["dates"])
        cum = c["cum"]
        x0, y0, x1, y1 = CV_BOX
        lo, hi = min(0.0, float(cum.min())) - 8, float(cum.max()) * 1.06

        def X(i: float) -> float:  # noqa: N802
            return x0 + i / (n - 1) * (x1 - x0)

        def Y(v: float) -> float:  # noqa: N802
            return y1 - (v - lo) / (hi - lo) * (y1 - y0)

        t_in = T.scene_in("curve")
        # holdout band
        ga = ease_out(ramp(now, T("c17", 0.0), 0.5))
        xh = X(c["first_ho"])
        cv.rect(xh, y0, xh + (x1 - xh) * ga, y1, GREEN, 0.06)
        a, dy = rise(now, T("c17", 0.2))
        label(cv, xh + 5, y0 + 9 + dy, "HELD OUT", a, GREEN, 5.0, tracking=1.8, key="b")
        # axis
        a0 = fade_in(now, t_in + 0.05, 0.3)
        cv.line([(x0, Y(0)), (x1, Y(0))], GREY, 0.45 * a0, 0.6)
        label(cv, x0, Y(0) + 10, "0R", a0, GREY, 4.6, tracking=1.0)
        label(
            cv,
            x0,
            y0 - 6,
            "CUMULATIVE R · BASE COSTS (ASSUMED) · BY TRADING DATE",
            a0,
            GREY,
            4.6,
            tracking=1.2,
        )
        # the curve: pre-holdout years first, then the held-out years as they are named
        p1 = ease_in_out(ramp(now, t_in + 0.2, T("c17", 0.5) - (t_in + 0.2)))
        p2 = ease_in_out(ramp(now, T("c17", 0.5), 2.0))
        upto = int(p1 * (c["first_ho"] - 1)) + int(p2 * (n - c["first_ho"]))
        if upto > 1:
            step = 2
            idx = [*range(0, upto, step), upto]
            pts = [(X(i), Y(float(cum[i]))) for i in idx]
            pre = [p for i, p in zip(idx, pts, strict=True) if i <= c["first_ho"]]
            post = [
                p for i, p in zip(idx, pts, strict=True) if i >= c["first_ho"] - step
            ]
            cv.line(pre, WHITE, 0.92, 0.9)
            if len(post) > 1:
                cv.line(post, GREEN, 0.95, 1.0)
            hx, hy = pts[-1]
            cv.dot(hx, hy, 1.7, GREEN if upto >= c["first_ho"] else WHITE, 1.0)
        # period results under the axis: positive in each
        rows = [
            (E["disc_years"], "DISCOVERY", "disc_base", 0, c["first_val"]),
            (E["val_years"], "VALIDATION", "val_base", c["first_val"], c["first_ho"]),
            (E["ho_years"], "HOLDOUT", "ho_base", c["first_ho"], n - 1),
        ]
        for k, (years, name, cid, i0, i1) in enumerate(rows):
            a, dy = rise(now, T("c18", 0.05 + 0.35 * k))
            xm = (X(i0) + X(i1)) / 2
            cv.line(
                [(X(i0) + 2, 566), (X(i1) - 2, 566)],
                GREEN if cid == "ho_base" else GREY,
                0.6 * a,
                0.7,
            )
            label(cv, xm, 578 + dy, years, a, GREY, 4.6, anchor="ms", tracking=1.0)
            label(cv, xm, 588 + dy, name, a, GREY, 4.2, anchor="ms", tracking=1.2)
            cv.text(xm, 603 + dy, E[cid], "xb", 8.6, WHITE, a, anchor="ms")
        # hero: the held-out result
        a, dy = rise(now, T("c17", 0.0))
        label(
            cv,
            L,
            158 + dy,
            f"{E['n_trades']} BACKTEST TRADES · {E['first_year']}–{E['ho_last_year']}",
            a,
            GREY,
            5.4,
            tracking=2.0,
        )
        if now >= T("c17", 0.5):
            p = ease_out(ramp(now, T("c17", 0.5), 1.25))
            val = E.value("ho_base")
            txt = E["ho_base"] if p >= 1 else f"+{val * p:.3f}R"
            cv.text(
                L,
                214,
                txt,
                "xb",
                52.0,
                WHITE,
                fade_in(now, T("c17", 0.5), 0.2),
                tracking=-1.0,
            )
            a, dy = rise(now, T("c17", 1.4))
            label(
                cv,
                L,
                233 + dy,
                f"PER TRADE · HELD-OUT YEARS {E['ho_years']} · BASE COSTS",
                a,
                GREY,
                5.4,
                tracking=2.0,
            )
        meta(cv, now, t_in + 0.1, f"t {E['ho_base_t']} · HOLDOUT")


# =========================================================================================
# 6. Real or luck: the random-direction null, then the top 1%
# =========================================================================================

NULL_X = (-0.06, 0.07)


@dataclass
class Luck:
    key: str = "luck"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        a, dy = rise(now, T("c19", 0.0))
        cv.text(L, 177 + dy, "REAL,", "xb", HEAD_SIZE, WHITE, a)
        a, dy = rise(now, T("c19", 0.35))
        cv.text(L, 177 + HEAD_SIZE * 1.16 + dy, "OR LUCK?", "xb", HEAD_SIZE, GREY, a)
        meta(
            cv,
            now,
            T("c19", 0.2),
            f"{E['first_year']}–{E['dv_last_year']} · {E['dv_n']} TRADES",
        )
        part_a = out_of(now, T("c23", -0.35), 0.45)
        if part_a > 0:
            self.null_part(cv, now, T, part_a)
        if now >= T("c23", -0.2):
            self.tail_part(cv, now, T, fade_in(now, T("c23", -0.2), 0.45))

    def null_part(self, cv: Canvas, now: float, T, a_all: float) -> None:  # noqa: N803
        nl = series("random_null")
        draws = np.array(nl["draws"])
        obs = nl["observed"]
        lo, hi = NULL_X
        x0, x1, ybase, ytop = L, R, 452.0, 300.0
        nb = 40
        edges = np.linspace(lo, hi, nb + 1)

        def X(v: float) -> float:  # noqa: N802
            return x0 + (v - lo) / (hi - lo) * (x1 - x0)

        full = np.histogram(draws, edges)[0]
        scale = (ybase - ytop) / full.max()
        k = int(len(draws) * ease_in_out(ramp(now, T("c20", 0.25), 2.6)))
        counts = np.histogram(draws[:k], edges)[0] if k else np.zeros(nb, int)
        old = cv.alpha
        cv.alpha *= a_all
        a = fade_in(now, T("c20", 0.0), 0.3)
        label(
            cv,
            L,
            278,
            f"{E['rand_draws']} RANDOM-DIRECTION VERSIONS OF THE SAME TRADES",
            a,
            GREY,
            4.8,
            tracking=1.3,
        )
        label(cv, L, 288, "MEAN R PER TRADE, EACH VERSION", a, GREY, 4.4, tracking=1.2)
        cv.line([(x0, ybase), (x1, ybase)], GREY, 0.5 * a, 0.6)
        label(cv, X(0), ybase + 11, "0R", a, GREY, 4.6, anchor="ms", tracking=1.0)
        lit = now >= T("c21", 0.1)
        bw = (x1 - x0) / nb
        for b in range(nb):
            if counts[b] == 0:
                continue
            xa = x0 + b * bw + 0.6
            better = edges[b + 1] > obs
            col = WHITE if (lit and better) else BAR_FILL
            cv.rect(
                xa,
                ybase - counts[b] * scale,
                xa + bw - 1.2,
                ybase - 0.4,
                col,
                0.8 if col == BAR_FILL else 1.0,
            )
        # running count while they fall
        if k and k < len(draws):
            label(cv, R, 278, f"{k:,}", 1.0, GREY, 4.8, anchor="rs", tracking=1.2)
        # the real directions
        if now >= T("c21", -0.15):
            xo = X(obs)
            g = ease_out(ramp(now, T("c21", -0.15), 0.5))
            cv.line(
                [(xo, ybase), (xo, ybase - (ybase - ytop + 8) * g)], GREEN, 1.0, 1.2
            )
            ch.ring(cv, xo, ytop - 12, now, T("c21", 0.3), GREEN, 1.0, r=3.4)
            a2, dy = rise(now, T("c21", 0.2))
            label(
                cv,
                xo - 6,
                ytop - 2 + dy,
                f"REAL DIRECTIONS {E['rand_obs']}",
                a2,
                GREEN,
                5.2,
                anchor="rs",
                tracking=1.4,
                key="b",
            )
            a3, dy = rise(now, T("c21", 0.5))
            label(
                cv,
                xo + 6,
                ybase - 52 + dy,
                f"{E['rand_ge']} OF {E['rand_draws']}",
                a3,
                WHITE,
                6.4,
                tracking=1.6,
                key="b",
            )
            label(cv, xo + 6, ybase - 43 + dy, "AS GOOD", a3, WHITE, 4.8, tracking=1.4)
            label(
                cv,
                xo + 6,
                ybase - 34 + dy,
                f"p {E['rand_p']}",
                a3,
                GREY,
                4.8,
                tracking=1.4,
            )
        a4, dy = rise(now, T("c22", 0.0))
        tsize = fit(cv, "BASICALLY A COIN FLIP", "b", 265, 2.6)
        label(
            cv, L, 500 + dy, "NOT A COIN FLIP", a4, WHITE, tsize, tracking=2.6, key="b"
        )
        a5, dy = rise(now, T("c22", 0.5))
        label(
            cv,
            L,
            518 + dy,
            "THE OPENING DIRECTION CARRIES INFORMATION",
            a5,
            GREY,
            5.0,
            tracking=1.6,
        )
        cv.alpha = old

    def tail_part(self, cv: Canvas, now: float, T, a_all: float) -> None:  # noqa: N803
        trades = series("trades_dv")["rows"]
        r = np.sort(np.array([t["r_base"] for t in trades]))
        n = len(r)
        top = n // 100
        x0, x1, y0, y1 = L, R, 290.0, 452.0
        rlo, rhi = -1.4, float(r.max()) + 0.3

        def X(i: float) -> float:  # noqa: N802
            return x0 + i / (n - 1) * (x1 - x0)

        def Y(v: float) -> float:  # noqa: N802
            return y1 - (v - rlo) / (rhi - rlo) * (y1 - y0)

        old = cv.alpha
        cv.alpha *= a_all
        label(
            cv,
            L,
            278,
            f"EVERY TRADE, SORTED BY RESULT · {E['dv_n']}",
            1.0,
            GREY,
            4.8,
            tracking=1.3,
        )
        cv.line([(x0, Y(0)), (x1, Y(0))], GREY, 0.45, 0.6)
        label(cv, x0, Y(0) - 4, "0R", 1.0, GREY, 4.6, tracking=1.0)
        g = ease_in_out(ramp(now, T("c23", -0.1), 0.9))
        m = int((n - top) * g)
        if m > 1:
            idx = [*range(0, m, 3), m - 1]
            cv.line([(X(i), Y(float(r[i]))) for i in idx], WHITE, 0.9, 0.9)
        # the best 1%: lit, then lifted away
        lift = ease_in_out(ramp(now, T("c24", -0.05), 0.7))
        if g > 0.98:
            for j in range(n - top, n):
                aa = fade_in(now, T("c23", 0.7), 0.25) * (1 - lift)
                cv.dot(X(j), Y(float(r[j])) - 30 * lift, 1.25, GREEN, aa)
            a, dy = rise(now, T("c23", 0.8))
            label(
                cv,
                X(n - 1) - 6,
                Y(float(r[-1])) + 4 + dy,
                f"BEST {E['top1_pct']} · {E['top1_n']} TRADES",
                a * (1 - lift),
                GREEN,
                5.0,
                anchor="rs",
                tracking=1.4,
                key="b",
            )
        # the average, on its own zoomed gauge
        gx0, gx1, gy = L, R, 500.0
        vlo, vhi = -0.02, 0.06

        def GX(v: float) -> float:  # noqa: N802
            return gx0 + (v - vlo) / (vhi - vlo) * (gx1 - gx0)

        ag = fade_in(now, T("c23", 0.3), 0.4)
        label(cv, L, gy - 30, "AVERAGE R PER TRADE", ag, GREY, 4.8, tracking=1.4)
        cv.rect(gx0, gy - 2, gx1, gy + 2, DARK_TRACK, ag)
        cv.rect(GX(0) - 0.5, gy - 6, GX(0) + 0.5, gy + 6, GREY, ag)
        label(cv, GX(0), gy + 14, "0R", ag, GREY, 4.6, anchor="ms", tracking=1.0)
        v0, v1 = E.value("dv_base"), E.value("ex_top1")
        s = ease_in_out(ramp(now, T("c24", 0.25), 0.9))
        xv = GX(v0 + (v1 - v0) * s)
        col = WHITE if s < 0.5 else RED
        cv.rect(xv - 1.1, gy - 9, xv + 1.1, gy + 9, col, ag)
        a1 = ag * (1 - ease_in_out(ramp(now, T("c24", 0.2), 0.3)))
        label(
            cv,
            xv,
            gy - 13,
            f"ALL TRADES {E['dv_base']}",
            a1,
            WHITE,
            5.2,
            anchor="ms",
            tracking=1.2,
            key="b",
        )
        a2, dy = rise(now, T("c24", 0.9))
        label(
            cv,
            xv,
            gy - 13 + dy,
            f"WITHOUT THE BEST {E['top1_n']}: {E['ex_top1']}",
            a2,
            RED,
            5.2,
            anchor="ms",
            tracking=1.2,
            key="b",
        )
        cv.alpha = old


# =========================================================================================
# 7. Lessons: the significance bar, and the data it would take
# =========================================================================================


@dataclass
class Lessons:
    key: str = "lessons"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        a, dy = rise(now, T("c25", -0.2))
        label(
            cv,
            L,
            158 + dy,
            "PRE-REGISTERED TEST · HOLM-ADJUSTED p",
            a,
            GREY,
            5.4,
            tracking=2.0,
        )
        # log-scaled p axis, 0.01 .. 1; the bar is 0.05
        x0, x1 = L, R

        def X(p: float) -> float:  # noqa: N802
            return x0 + (np.log10(p) + 2) / 2 * (x1 - x0)

        xa = X(E.value("alpha"))
        g = ease_out(ramp(now, T("c25", 0.0), 0.5))
        for y in (206.0, 252.0):
            cv.rect(x0, y - 4, x1, y + 4, DARK_TRACK, a)
        cv.rect(x0, 192, xa, 266, GREEN, 0.07 * g)
        cv.line([(xa, 186), (xa, 186 + 84 * g)], GREEN, 0.9 * g, 0.9)
        label(
            cv,
            xa + 4,
            192,
            f"PASS: BELOW {E['alpha']}",
            g,
            GREEN,
            4.8,
            tracking=1.4,
            key="b",
        )
        for k, (cid, name, years) in enumerate(
            (
                ("holm_disc", "DISCOVERY", "disc_years"),
                ("holm_val", "VALIDATION", "val_years"),
            )
        ):
            y = 206.0 + 46 * k
            t0 = T("c25", 0.35 + 0.45 * k)
            gb = ease_out(ramp(now, t0, 0.7))
            target = X(E.value(cid))
            cv.rect(x0, y - 4, x0 + (target - x0) * gb, y + 4, BAR_FILL, 0.85 * a)
            a2, dy = rise(now, t0)
            label(
                cv,
                x0,
                y - 9 + dy,
                f"{name} {E[years]}",
                a2,
                WHITE,
                5.4,
                tracking=1.8,
                key="b",
            )
            if gb > 0.95:
                cv.text(target + 4, y + 3.6, E[cid], "xb", 9.0, WHITE, a2)
        a3, dy = rise(now, T("c25", 1.5))
        size = fit(cv, "NO SIGNIFICANT", "xb", 328) * 0.8
        cv.text(L, 302 + dy, "BAR NOT CLEARED.", "xb", size, RED, a3)
        # power: the data it would take
        a4, dy = rise(now, T("c26", -0.1))
        label(
            cv,
            L,
            360 + dy,
            "TO CONFIRM AN EFFECT THIS SMALL (P912 POWER ANALYSIS)",
            a4,
            GREY,
            5.0,
            tracking=1.6,
        )
        need = E.value("dates_needed")
        have = E.value("dv_dates")
        full = R - L
        for k, (txt, val, col, t0) in enumerate(
            (
                (
                    f"TESTED · {E['dv_dates']} TRADING DATES, {E['first_year']}–{E['dv_last_year']}",
                    have,
                    BAR_FILL,
                    T("c26", 0.1),
                ),
                (
                    f"NEEDED · ≈{E['dates_needed']} TRADING DATES",
                    need,
                    GREEN,
                    T("c26", 0.6),
                ),
            )
        ):
            y = 392.0 + 40 * k
            gb = ease_out(ramp(now, t0, 0.8))
            a5, dy = rise(now, t0)
            label(cv, L, y - 8 + dy, txt, a5, WHITE, 5.4, tracking=1.6, key="b")
            cv.rect(L, y - 3, R, y + 5, DARK_TRACK, a5)
            cv.rect(L, y - 3, L + full * val / need * gb, y + 5, col, 0.85 * a5)
        a6, dy = rise(now, T("c26", 1.2))
        big = fit(cv, "≈15 YEARS", "xb", 250)
        cv.text(
            L,
            520 + dy,
            f"≈{E['years_needed']} YEARS",
            "xb",
            big,
            WHITE,
            a6,
            tracking=-0.5,
        )
        label(
            cv,
            L,
            538 + dy,
            "OF DATA, AT THE ESTIMATE · LIKELY OPTIMISTIC",
            a6,
            GREY,
            5.0,
            tracking=1.6,
        )


# =========================================================================================
# 8. Verdict, in episode 01's grammar; then the end card
# =========================================================================================


@dataclass
class Verdict:
    key: str = "verdict"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t_in = T("c27", -0.55)
        background_chart(cv, now, t_in - 4.0, t_in + 12.0, 0.20)
        a, dy = rise(now, t_in + 0.4)
        label(
            cv,
            L,
            160 + dy,
            f"OPENING DRIFT · {E['universe']}",
            a,
            GREY,
            5.4,
            tracking=2.0,
        )
        cv.text(
            L,
            222 + dy,
            E["dv_base"],
            "xb",
            fit(cv, "+0.046R", "xb", 230),
            WHITE,
            a,
            tracking=-0.8,
        )
        label(
            cv,
            L,
            242 + dy,
            f"PER TRADE · BASE COSTS (ASSUMED) · {E['first_year']}–{E['dv_last_year']}",
            a,
            GREY,
            5.4,
            tracking=2.0,
        )
        cv.line([(L, 265), (R, 265)], GREY, 0.18 * a, 0.5)
        q = fit(cv, "RECLAIM?", "xb", 152)
        a, dy = rise(now, T("c27", 0.0))
        cv.text(L, 305 + dy, "CLOSE?", "xb", q, GREY, a)
        a, dy = rise(now, T("c27", 0.45))
        cv.text(282, 305 + dy, "YES.", "xb", q, GREEN, a)
        a, dy = rise(now, T("c28", 0.0))
        cv.text(L, 344 + dy, "PROVEN?", "xb", q, GREY, a)
        a, dy = rise(now, T("c28", 0.45))
        cv.text(282, 344 + dy, "NO.", "xb", q, RED, a)
        a, dy = rise(now, T("c29", -0.1))
        cv.line([(L, 374), (R, 374)], GREY, 0.18 * a, 0.5)
        for k, (what, state, t0) in enumerate(
            (
                (
                    f"BROKER COST AT {E['rule_entry_time']}",
                    "NOT MEASURED",
                    T("c29", 0.0),
                ),
                ("NEW, UNTOUCHED DATA", "NOT YET", T("c29", 0.9)),
            )
        ):
            a, dy = rise(now, t0)
            y = 404 + 30 * k
            label(cv, L, y + dy, what, a, WHITE, 6.6, tracking=2.2, key="b")
            label(cv, R, y + dy, state, a, RED, 6.6, anchor="rs", tracking=2.2, key="b")
        cv.line(
            [(L, 484), (R, 484)], GREY, 0.18 * fade_in(now, T("c30", -0.6), 0.3), 0.5
        )
        tsize = fit(cv, "HIGH RECLAIM RATE", "b", 248, 3.2)
        a, dy = rise(now, T("c30", -0.45))
        label(
            cv, L, 518 + dy, "POSITIVE BACKTEST", a, WHITE, tsize, tracking=3.2, key="b"
        )
        a, dy = rise(now, T("c30", -0.05))
        cv.text(L + 1, 562 + dy, "≠", "xb", 24.0, GREEN, a)
        a, dy = rise(now, T("c30", 0.3))
        label(cv, L, 590 + dy, "PROVEN EDGE", a, WHITE, tsize, tracking=3.2, key="b")


@dataclass
class EndCard:
    key: str = "end"

    def draw(self, cv: Canvas, now: float, T) -> None:  # noqa: N803
        t0 = T("c31", -0.55)
        background_chart(cv, now, t0 - 11.0, t0 + 6.0, 0.16)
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
            "RESEARCH  ·  AURUM P911 · P912",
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
            "STATUS: INCONCLUSIVE · NOT TRADING ADVICE",
            a2,
            GREY,
            7.4,
            tracking=2.4,
        )
        label(
            cv,
            L + 15,
            458 + dy2,
            "COSTS ASSUMED · RULE CHART ILLUSTRATIVE",
            a2,
            GREY,
            7.4,
            tracking=2.4,
        )


__all__ = ["LEVEL", "Curve", "EndCard", "Lessons", "Luck", "Verdict", "clamp"]
