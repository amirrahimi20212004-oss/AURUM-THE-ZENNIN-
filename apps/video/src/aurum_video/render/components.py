"""Reusable scene components.

A component draws one scene at scene-local time `t`. It gets numbers only
through `Ctx.v` (a claim's value) and words only through the scene's
resolved text or `Ctx.f` (a template filled from claims). Axis ticks and
structural labels ("STOP", "median") are drawn here; they are scales and
names, never measurements.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta

from ..contract import CandleSeries, Unavailable, VideoEvidence
from ..story import Scene, Storyboard, fill
from .canvas import Canvas, clamp01, ease_back, ease_in_out, ease_out, phase, pulse
from .replay import ReplayClock, draw_replay
from .theme import LAYOUT, PALETTE, RGB

# Inset by the camera push-in so zoomed text still lands inside the safe area.
L, R = LAYOUT.safe_left + 12, LAYOUT.safe_right - 12
W = R - L
MID = LAYOUT.width / 2
# Centre of the safe area, not the frame: the right-hand action rail makes it asymmetric.
CX = (L + R) / 2

COLOURS: dict[str, RGB] = {
    "red": PALETTE.red,
    "green": PALETTE.green,
    "gold": PALETTE.gold,
    "text": PALETTE.text,
    "amber": PALETTE.amber,
    "blue": PALETTE.blue,
}

KICKER = {
    "hypothesis": "HYPOTHESIS",
    "test": "METHOD",
    "results": "RESULT",
    "twist": "TWIST",
    "conclusion": "CONCLUSION",
}


@dataclass
class Ctx:
    ev: VideoEvidence
    board: Storyboard

    def v(self, cid: str) -> float:
        value = self.ev.claim(cid).value
        if isinstance(value, bool) or not isinstance(value, int | float):
            raise TypeError(f"claim {cid} is not numeric")
        return float(value)

    def f(self, template: str) -> str:
        return fill(template, self.ev.claims)[0]


def appear(t: float, start: float, length: float = 0.45) -> tuple[float, float]:
    """Opacity and upward offset for an element entering at `start`."""
    a = ease_out(phase(t, start, length))
    return a, (1 - a) * 34


def fmt_signed(x: float, digits: int = 3) -> str:
    s = f"{x:+.{digits}f}"
    return s.replace("-", "−")


def header(cv: Canvas, sc: Scene, t: float, y: float = 268) -> float:
    kicker = KICKER.get(sc.spec.role, "")
    if kicker:
        a, dy = appear(t, 0.05)
        cv.rect(L, y + dy - 4, L + 46 * a, y + dy, PALETTE.gold, a)
        cv.text(
            L + 62, y + dy, kicker, "bold", 26, PALETTE.gold, a, anchor="lm", tracking=5
        )
    a, dy = appear(t, 0.15, 0.5)
    yy = y + 44 + dy
    for line in cv.wrap(sc.headline, "display_bold", 64, W):
        cv.text(L, yy, line, "display_bold", 64, PALETTE.text, a)
        yy += 74
    return yy - dy


# --- 1. hook ------------------------------------------------------------------------


def hook(cv: Canvas, sc: Scene, t: float, ctx: Ctx) -> None:
    px = 96
    lines = cv.wrap(sc.headline, "display", px, W)
    y = 560 - (len(lines) - 1) * px * 0.55
    g = ease_out(phase(t, 0.0, 0.6))
    cv.rect(L, y - 112, L + 170 * g, y - 104, PALETTE.gold, g)
    k = 0
    for line in lines:
        x: float = L
        for word in line.split():
            a, dy = appear(t, 0.12 + 0.075 * k, 0.35)
            colour = PALETTE.gold if any(ch.isdigit() for ch in word) else PALETTE.text
            cv.text(x, y + dy, word, "display", px, colour, a, anchor="ls")
            x += cv.measure(word + " ", "display", px)[0] + 4
            k += 1
        y += px * 1.08
    for line in sc.lines:
        a, dy = appear(t, 0.2 + 0.075 * k + 0.25, 0.5)
        y = cv.paragraph(L, y + 40 + dy, line, W, "semibold", 54, PALETTE.muted, a) - dy


# --- 2. experiment introduction ---------------------------------------------------------


def title(cv: Canvas, sc: Scene, t: float, ctx: Ctx) -> None:
    exp = sc.headline
    shown = exp[: max(0, min(len(exp), int(phase(t, 0.1, 0.5) * (len(exp) + 1))))]
    cv.text(CX, 600, shown, "mono", 200, PALETTE.gold, 1.0, anchor="ms")
    g = ease_in_out(phase(t, 0.4, 0.8))
    cv.rect(CX - 260 * g, 650, CX + 260 * g, 654, PALETTE.gold, 0.8)
    styles = [
        ("display_bold", 64, PALETTE.text),
        ("semibold", 48, PALETTE.text),
        ("medium", 40, PALETTE.muted),
    ]
    y = 760.0
    for i, line in enumerate(sc.lines):
        key, px, colour = styles[min(i, len(styles) - 1)]
        a, dy = appear(t, 0.7 + 0.22 * i)
        cv.text(CX, y + dy, line, key, px, colour, a, anchor="ms")
        y += px * 1.55


# --- 3. hypothesis: the rule as a schematic ----------------------------------------------


def rule(cv: Canvas, sc: Scene, t: float, ctx: Ctx) -> None:
    header(cv, sc, t)
    a0, _ = appear(t, 0.3)
    cv.text(
        R,
        268,
        "SCHEMATIC · NOT PRICE DATA",
        "bold",
        22,
        PALETTE.amber,
        a0,
        anchor="rm",
        tracking=2,
    )
    x0, x1, x_end = 172.0, 260.0, 860.0
    hi, lo, entry = 800.0, 900.0, 818.0
    target_y = 520.0
    # the opening-range candle
    a, _ = appear(t, 0.35)
    cv.rect(x0 - 22, hi - 26, x1 + 18, lo + 26, PALETTE.gold, 0.10 * a, r=10)
    cv.outline(x0 - 22, hi - 26, x1 + 18, lo + 26, PALETTE.gold, 0.7 * a, 2, r=10)
    cx = (x0 + x1) / 2
    cv.line([(cx, hi), (cx, lo)], PALETTE.green, a, 4)
    cv.rect(cx - 26, 812, cx + 26, 884, PALETTE.green, a, r=3)
    cv.text(
        cx,
        lo + 66,
        "OPENING RANGE",
        "bold",
        24,
        PALETTE.gold,
        a,
        anchor="mt",
        tracking=2,
    )
    # entry
    g = ease_in_out(phase(t, 1.0, 0.9))
    a, _ = appear(t, 1.0)
    cv.line(
        [(x1 + 18, entry), (x1 + 18 + (x_end - x1 - 18) * g, entry)], PALETTE.gold, a, 3
    )
    cv.circle(x1 + 18, entry, 10, PALETTE.gold, a)
    cv.text(x1 + 40, entry - 16, "ENTRY", "bold", 26, PALETTE.gold, a, anchor="lb")
    # stop
    g = ease_in_out(phase(t, 1.6, 0.9))
    a, _ = appear(t, 1.6)
    cv.dashed(x1 + 18, lo, x1 + 18 + (x_end - x1 - 18) * g, PALETTE.red, a, 4)
    cv.text(
        x1 + 40,
        lo + 14,
        "STOP · OTHER END OF THE RANGE",
        "bold",
        24,
        PALETTE.red,
        a,
        anchor="lt",
    )
    # target, with an honest axis break
    g = ease_in_out(phase(t, 2.3, 0.9))
    a, _ = appear(t, 2.3)
    cv.dashed(x1 + 18, target_y, x1 + 18 + (x_end - x1 - 18) * g, PALETTE.green, a, 4)
    cv.text(
        x1 + 40,
        target_y - 14,
        ctx.f(sc.spec.params["target_tpl"]),
        "bold",
        30,
        PALETTE.green,
        a,
        anchor="lb",
    )
    bx = x1 + 70
    cv.line([(bx, entry - 12), (bx, 700)], PALETTE.faint, a, 2)
    cv.line([(bx, 640), (bx, target_y + 12)], PALETTE.faint, a, 2)
    cv.line([(bx - 14, 708), (bx + 14, 692)], PALETTE.faint, a, 3)
    cv.line([(bx - 14, 648), (bx + 14, 632)], PALETTE.faint, a, 3)
    cv.text(
        bx + 24,
        670,
        "NOT TO SCALE",
        "medium",
        22,
        PALETTE.faint,
        a,
        anchor="lm",
        tracking=2,
    )
    # time exit
    a, _ = appear(t, 3.1)
    yy = target_y - 30.0
    while yy < lo + 40:
        cv.line([(x_end, yy), (x_end, min(yy + 14, lo + 40))], PALETTE.muted, a, 3)
        yy += 24
    cv.text(
        x_end,
        lo + 66,
        "OR EXIT AT THE CLOSE",
        "bold",
        24,
        PALETTE.muted,
        a,
        anchor="rt",
        tracking=2,
    )
    a, dy = appear(t, 3.6)
    cv.text(L, 1110 + dy, "RULE SOURCE", "bold", 20, PALETTE.faint, a, tracking=3)
    cv.paragraph(L, 1146 + dy, sc.lines[0], W, "medium", 30, PALETTE.muted, a)


# --- 4. methodology ----------------------------------------------------------------------


def _lock(cv: Canvas, x: float, y: float, c: RGB, a: float) -> None:
    cv.arc(x, y - 10, 13, 180, 360, c, a, 4)
    cv.rect(x - 18, y - 10, x + 18, y + 16, c, a, r=4)


def test(cv: Canvas, sc: Scene, t: float, ctx: Ctx) -> None:
    y = header(cv, sc, t)
    a, dy = appear(t, 0.35)
    cv.paragraph(L, y + 8 + dy, sc.lines[0], W, "medium", 34, PALETTE.muted, a)
    top = y + 110
    for i, (label, y0, y1, n) in enumerate(sc.spec.params["splits"]):
        s = ease_out(phase(t, 0.6 + 0.3 * i, 0.55))
        yy = top + i * 168
        yy += (
            1 - s
        ) * 40  # rise, never slide: a sideways entrance passes under the action rail
        holdout = i == 2
        cv.rect(L, yy, R, yy + 140, PALETTE.panel, s, r=18)
        cv.outline(
            L,
            yy,
            R,
            yy + 140,
            PALETTE.gold if holdout else PALETTE.panel_edge,
            s,
            2,
            r=18,
        )
        cv.text(
            L + 36,
            yy + 46,
            label,
            "bold",
            28,
            PALETTE.gold if holdout else PALETTE.text,
            s,
            anchor="lm",
            tracking=3,
        )
        cv.text(
            L + 36,
            yy + 98,
            f"{int(ctx.v(y0))}–{int(ctx.v(y1))}",
            "mono_medium",
            34,
            PALETTE.muted,
            s,
            anchor="lm",
        )
        cv.text(
            R - 36,
            yy + 60,
            f"{int(ctx.v(n)):,}",
            "mono",
            54,
            PALETTE.text,
            s,
            anchor="rm",
        )
        cv.text(
            R - 36,
            yy + 108,
            "trades",
            "medium",
            26,
            PALETTE.muted,
            s,
            anchor="rm",
        )
        if holdout:
            _lock(cv, R - 250, yy + 64, PALETTE.gold, s)
    a, dy = appear(t, 1.8)
    yb = top + 3 * 168 + 10
    cv.text(
        L,
        yb + dy,
        ctx.f(sc.spec.params["holdout_tpl"]).upper(),
        "bold",
        22,
        PALETTE.gold,
        a,
        tracking=2,
    )
    a, dy = appear(t, 2.3)
    cv.paragraph(
        L,
        yb + 54 + dy,
        "“" + sc.lines[1].rstrip(":") + "”",
        W,
        "medium",
        32,
        PALETTE.text,
        a,
    )


# --- 5. win/loss (exit) counter ------------------------------------------------------------


def exit_counter(cv: Canvas, sc: Scene, t: float, ctx: Ctx) -> None:
    y = header(cv, sc, t)
    top = y + 60
    for i, (label_tpl, n_id, share_id, colour_key) in enumerate(sc.spec.params["rows"]):
        c = COLOURS[colour_key]
        start = 0.5 + 0.45 * i
        a, dy = appear(t, start)
        prog = ease_out(phase(t, start + 0.1, 1.5))
        yy = top + i * 210 + dy
        n, share = ctx.v(n_id), ctx.v(share_id)
        cv.text(L, yy, ctx.f(label_tpl), "bold", 28, PALETTE.muted, a, tracking=3)
        cv.text(L, yy + 112, f"{round(n * prog):,}", "mono", 96, c, a, anchor="ls")
        cv.text(
            R,
            yy + 112,
            f"{share * prog:.1%}",
            "semibold",
            56,
            PALETTE.text,
            a,
            anchor="rs",
        )
        cv.rect(L, yy + 140, R, yy + 156, PALETTE.panel, a, r=8)
        cv.rect(L, yy + 140, L + max(8.0, W * share * prog), yy + 156, c, a, r=8)
    a, dy = appear(t, 2.4)
    cv.text(
        L,
        top + 3 * 210 + 10 + dy,
        ctx.f(sc.spec.params["footer_tpl"]),
        "medium",
        28,
        PALETTE.muted,
        a,
    )


# --- 6. risk-to-reward: where the R comes from -------------------------------------------


def r_contribution(cv: Canvas, sc: Scene, t: float, ctx: Ctx) -> None:
    y = header(cv, sc, t)
    a, dy = appear(t, 0.3)
    cv.text(
        L, y + 6 + dy, ctx.f(sc.spec.params["unit_tpl"]), "medium", 28, PALETTE.muted, a
    )
    rows = sc.spec.params["rows"]
    values = [ctx.v(cid) for _l, cid, _c in rows]
    scale = 330 / max(abs(v) for v in values)
    top = y + 90
    zero_a, _ = appear(t, 0.4)
    bottom = top + len(rows) * 132
    cv.line([(MID, top - 20), (MID, bottom - 40)], PALETTE.faint, zero_a, 2)
    for i, ((label_tpl, _cid, colour_key), v) in enumerate(
        zip(rows, values, strict=True)
    ):
        net = i == len(rows) - 1
        yy = top + i * 132 + (26 if net else 0)
        start = 0.6 + 0.4 * i
        a, _ = appear(t, start)
        g = ease_back(phase(t, start, 0.8))
        c = COLOURS[colour_key]
        if net:
            cv.line([(L, yy - 26), (R, yy - 26)], PALETTE.panel_edge, a, 2)
        cv.text(L, yy, ctx.f(label_tpl), "bold", 26, PALETTE.muted, a, tracking=3)
        x_end = MID + v * scale * g
        cv.rect(MID, yy + 34, x_end, yy + 90, c, a, r=6)
        label = fmt_signed(v)
        lw = cv.measure(label, "mono", 40)[0]
        if v >= 0:
            lx, anchor = x_end + 16, "lm"
            if lx + lw > R:
                lx, anchor = x_end - 16, "rm"
        else:
            lx, anchor = x_end - 16, "rm"
            if lx - lw < L:
                lx, anchor = x_end + 16, "lm"
        cv.text(lx, yy + 62, label, "mono", 40, PALETTE.text, a, anchor=anchor)
    a, dy = appear(t, 2.6)
    cy = bottom + 6 + dy
    lines = cv.wrap(ctx.f(sc.spec.params["callout_tpl"]), "semibold", 40, W - 40)
    cv.rect(L, cy, L + 6, cy + len(lines) * 52 - 8, PALETTE.gold, a)
    for k, line in enumerate(lines):
        cv.text(L + 30, cy + k * 52, line, "semibold", 40, PALETTE.text, a)


# --- 7. statistical distribution --------------------------------------------------------------


def distribution(cv: Canvas, sc: Scene, t: float, ctx: Ctx) -> None:
    y = header(cv, sc, t)
    q = [ctx.v(c) for c in sc.spec.params["q_claims"]]
    lo_r, hi_r = -1.0, 8.0
    x0, x1 = L + 40, R - 34

    def X(r: float) -> float:  # noqa: N802
        return x0 + (r - lo_r) / (hi_r - lo_r) * (x1 - x0)

    mid_y = y + 330
    a, _ = appear(t, 0.3)
    cv.rect(X(lo_r), mid_y - 150, X(0), mid_y + 150, PALETTE.red, 0.08 * a)
    cv.text(
        X(lo_r) + 10,
        mid_y - 170,
        "LOSS",
        "bold",
        22,
        PALETTE.red,
        a,
        anchor="ls",
        tracking=2,
    )
    cv.line([(x0, mid_y + 190), (x1, mid_y + 190)], PALETTE.faint, a, 2)
    for r in (0, 2, 4, 6, 8):
        cv.line([(X(r), mid_y + 184), (X(r), mid_y + 196)], PALETTE.faint, a, 2)
        cv.text(
            X(r),
            mid_y + 214,
            f"{r:+d}R" if r else "0R",
            "mono_medium",
            24,
            PALETTE.muted,
            a,
            anchor="mt",
        )
    cv.line([(X(0), mid_y - 150), (X(0), mid_y + 150)], PALETTE.red, 0.6 * a, 2)
    g = ease_in_out(phase(t, 0.6, 1.0))
    med = q[2]
    lo_w, hi_w = med + (q[0] - med) * g, med + (q[4] - med) * g
    cv.line(
        [(X(lo_w), mid_y), (X(hi_w), mid_y)], PALETTE.gold_soft, 1.0 if g > 0 else 0, 4
    )
    for xq in (lo_w, hi_w):
        cv.line(
            [(X(xq), mid_y - 40), (X(xq), mid_y + 40)],
            PALETTE.gold_soft,
            1.0 if g > 0 else 0,
            4,
        )
    g2 = ease_out(phase(t, 1.2, 0.8))
    if g2 > 0:
        cv.rect(
            X(med + (q[1] - med) * g2),
            mid_y - 90,
            X(med + (q[3] - med) * g2),
            mid_y + 90,
            PALETTE.gold,
            0.55 * g2,
            r=8,
        )
    a2, _ = appear(t, 1.6)
    cv.line([(X(med), mid_y - 110), (X(med), mid_y + 110)], PALETTE.text, a2, 6)
    cv.text(
        X(med),
        mid_y - 130,
        f"median {fmt_signed(med, 1)}R",
        "mono",
        40,
        PALETTE.text,
        a2,
        anchor="ms",
    )
    a3, _ = appear(t, 2.1)
    for xq, name in ((q[0], "5th pct"), (q[4], "95th pct")):
        cv.text(X(xq), mid_y + 64, name, "medium", 22, PALETTE.muted, a3, anchor="mt")
        cv.text(
            X(xq),
            mid_y + 96,
            fmt_signed(xq, 2),
            "mono_medium",
            24,
            PALETTE.muted,
            a3,
            anchor="mt",
        )
    cv.text(
        MID, mid_y + 128, "middle half", "medium", 22, PALETTE.gold, a3, anchor="mt"
    )
    a4, dy = appear(t, 2.5)
    cv.paragraph(
        L,
        mid_y + 290 + dy,
        ctx.f(sc.spec.params["n_tpl"]),
        W,
        "medium",
        28,
        PALETTE.muted,
        a4,
    )


# --- 8. strategy comparison across splits -------------------------------------------------


def split_decay(cv: Canvas, sc: Scene, t: float, ctx: Ctx) -> None:
    y = header(cv, sc, t)
    series = sc.spec.params["series"]
    top, bottom = y + 140, y + 600
    xs = [L + 130, MID, R - 130]
    lo_v, hi_v = 0.0, 0.7

    def Y(v: float) -> float:  # noqa: N802
        return bottom - (v - lo_v) / (hi_v - lo_v) * (bottom - top)

    a, _ = appear(t, 0.2)
    for v in (0.0, 0.2, 0.4, 0.6):
        cv.line([(L, Y(v)), (R, Y(v))], PALETTE.grid, a, 2)
        cv.text(
            L,
            Y(v) - 8,
            f"{v:+.1f}R" if v else "0R",
            "mono_medium",
            22,
            PALETTE.faint,
            a,
            anchor="lb",
        )
    names = [
        ("DISCOVERY", "discovery"),
        ("VALIDATION", "validation"),
        ("HOLDOUT", "holdout"),
    ]
    for x, (name, key) in zip(xs, names, strict=True):
        cv.text(
            x, bottom + 34, name, "bold", 24, PALETTE.muted, a, anchor="mt", tracking=2
        )
        cv.text(
            x,
            bottom + 70,
            f"{int(ctx.v(key + '_y0'))}–{int(ctx.v(key + '_y1'))}",
            "mono_medium",
            24,
            PALETTE.faint,
            a,
            anchor="mt",
        )
    for k, (label_tpl, ids, colour_key) in enumerate(series):
        c = COLOURS[colour_key]
        vals = [ctx.v(i) for i in ids]
        g = ease_in_out(phase(t, 0.6 + 0.9 * k, 1.4))
        pts = [(x, Y(v)) for x, v in zip(xs, vals, strict=True)]
        upto = g * (len(pts) - 1)
        drawn = [pts[0]]
        for j in range(1, len(pts)):
            f = clamp01(upto - (j - 1))
            if f <= 0:
                break
            px, py = pts[j - 1]
            qx, qy = pts[j]
            drawn.append((px + (qx - px) * f, py + (qy - py) * f))
        cv.line(drawn, c, 1.0 if g > 0 else 0, 6)
        for j, (px, py) in enumerate(pts):
            if upto >= j - 0.001 and g > 0:
                cv.circle(px, py, 11, c)
                above = colour_key == "gold"
                cv.text(
                    px,
                    py + (-24 if above else 30),
                    fmt_signed(vals[j]),
                    "mono",
                    34,
                    c,
                    anchor="mb" if above else "mt",
                )
        a2, _ = appear(t, 0.6 + 0.9 * k)
        cv.rect(L + k * 330, top - 70, L + k * 330 + 28, top - 58, c, a2, r=3)
        cv.text(
            L + k * 330 + 40,
            top - 64,
            ctx.f(label_tpl),
            "bold",
            24,
            c,
            a2,
            anchor="lm",
            tracking=2,
        )
    a3, dy = appear(t, 3.2)
    cv.text(
        L,
        bottom + 116 + dy,
        "R per trade taken, by exit channel",
        "medium",
        28,
        PALETTE.muted,
        a3,
    )


# --- 9. execution-cost impact ------------------------------------------------------------------


def cost_impact(cv: Canvas, sc: Scene, t: float, ctx: Ctx) -> None:
    y = header(cv, sc, t)
    p = sc.spec.params
    bps = [0.0, 1.0, 3.0, 5.0]
    top, bottom = y + 200, y + 680
    x0, x1 = L + 118, R - 30
    all_vals = [ctx.v(i) for _l, ids, _c, _b in p["series"] for i in ids]
    lo_v = min(all_vals) - 0.04
    hi_v = max(all_vals) + 0.06

    def X(b: float) -> float:  # noqa: N802
        return x0 + b / 5.0 * (x1 - x0)

    def Y(v: float) -> float:  # noqa: N802
        return bottom - (v - lo_v) / (hi_v - lo_v) * (bottom - top)

    a, _ = appear(t, 0.2)
    cv.rect(x0, Y(0), x1, bottom, PALETTE.red, 0.07 * a)
    cv.line([(x0, Y(0)), (x1, Y(0))], PALETTE.text, 0.5 * a, 2)
    cv.text(
        x1 - 8,
        bottom - 12,
        "LOSING MONEY",
        "bold",
        20,
        PALETTE.red,
        0.8 * a,
        anchor="rb",
        tracking=2,
    )
    for b in range(6):
        cv.text(
            X(b), bottom + 22, f"{b}", "mono_medium", 26, PALETTE.muted, a, anchor="mt"
        )
    cv.text(
        (x0 + x1) / 2,
        bottom + 64,
        "round-trip cost, basis points",
        "medium",
        26,
        PALETTE.muted,
        a,
        anchor="mt",
    )
    # realistic band
    a_r, _ = appear(t, 3.0)
    rc = ctx.v(p["realistic_claim"])
    cv.rect(X(rc) - 26, top - 10, X(rc) + 26, bottom, PALETTE.amber, 0.12 * a_r)
    cv.text(
        X(rc),
        top - 22,
        ctx.f(p["realistic_tpl"]),
        "bold",
        24,
        PALETTE.amber,
        a_r,
        anchor="mb",
        tracking=2,
    )
    for k, (label_tpl, ids, colour_key, be_id) in enumerate(p["series"]):
        c = COLOURS[colour_key]
        vals = [ctx.v(i) for i in ids]
        g = ease_in_out(phase(t, 0.6 + 0.5 * k, 2.0))
        b_now = 5.0 * g
        pts = [(X(b), Y(v)) for b, v in zip(bps, vals, strict=True) if b <= b_now]
        if g > 0 and b_now < 5.0:
            # interpolate the moving head between ladder points (the
            # ladder is linear in cost, so this is the experiment's own line)
            j = max(i for i, b in enumerate(bps) if b <= b_now)
            if j < len(bps) - 1:
                f = (b_now - bps[j]) / (bps[j + 1] - bps[j])
                pts.append((X(b_now), Y(vals[j] + (vals[j + 1] - vals[j]) * f)))
        cv.line(pts, c, 1.0 if g > 0 else 0, 6)
        for bp, v in zip(bps, vals, strict=True):
            if bp <= b_now and g > 0:
                cv.circle(X(bp), Y(v), 9, c)
        if g > 0:
            cv.text(
                X(0) - 14, Y(vals[0]), fmt_signed(vals[0]), "mono", 26, c, anchor="rm"
            )
        if b_now >= 3.0:
            cv.text(
                X(3) + 18,
                Y(vals[2]) + (-16 if k == 1 else 16),
                fmt_signed(vals[2]),
                "mono",
                30,
                c,
                anchor="lb" if k == 1 else "lt",
            )
        # legend row: series name, then where it crosses zero
        ly = top - 150 + 44 * k
        a_l, _ = appear(t, 0.6 + 0.5 * k)
        cv.rect(L, ly - 6, L + 28, ly + 6, c, a_l, r=3)
        cv.text(
            L + 40, ly, ctx.f(label_tpl), "bold", 24, c, a_l, anchor="lm", tracking=2
        )
        a_b, _ = appear(t, 3.6 + 0.3 * k)
        be = ctx.v(be_id)
        cv.text(
            R,
            ly,
            f"breaks even at {be:.2f} bps",
            "mono_medium",
            26,
            c,
            a_b,
            anchor="rm",
        )
        cv.ring(X(be), Y(0), 14, c, a_b, 4)
    a_c, dy = appear(t, 4.6)
    cv.paragraph(
        L,
        bottom + 116 + dy,
        ctx.f(p["callout_tpl"]),
        W,
        "semibold",
        38,
        PALETTE.text,
        a_c,
    )


# --- extra findings -------------------------------------------------------------------------------


def gap_condition(cv: Canvas, sc: Scene, t: float, ctx: Ctx) -> None:
    y = header(cv, sc, t)
    p = sc.spec.params
    a, dy = appear(t, 0.4)
    cv.text(
        L,
        y + 170 + dy,
        ctx.f(p["lift_tpl"]),
        "display",
        150,
        PALETTE.gold,
        a,
        anchor="ls",
    )
    cv.text(
        L,
        y + 230 + dy,
        "lift for mornings opening on a wide overnight gap",
        "medium",
        30,
        PALETTE.muted,
        a,
    )
    cv.text(L, y + 280 + dy, ctx.f(p["t_tpl"]), "mono_medium", 30, PALETTE.muted, a)
    a2, dy2 = appear(t, 1.0)
    cv.text(L, y + 360 + dy2, ctx.f(p["wf_tpl"]), "semibold", 38, PALETTE.text, a2)
    be, rc = ctx.v(p["be_claim"]), ctx.v(p["cost_claim"])
    top = y + 440
    scale = W / 4.0
    for i, (label, v, c) in enumerate(
        (("BREAKS EVEN AT", be, PALETTE.gold), ("REALISTIC COST", rc, PALETTE.amber))
    ):
        s = ease_out(phase(t, 1.8 + 0.5 * i, 0.9))
        yy = top + i * 130
        cv.text(L, yy, label, "bold", 24, PALETTE.muted, s, tracking=3)
        cv.rect(L, yy + 40, L + scale * v * s, yy + 84, c, s, r=6)
        cv.text(
            L + scale * v * s + 14,
            yy + 62,
            f"{v:.2f} bps",
            "mono",
            34,
            c,
            s,
            anchor="lm",
        )
    a3, dy3 = appear(t, 3.4)
    cv.outline(L, top + 270 + dy3, L + 360, top + 340 + dy3, PALETTE.red, a3, 3, r=35)
    cv.text(
        L + 180,
        top + 305 + dy3,
        "INSUFFICIENT",
        "bold",
        32,
        PALETTE.red,
        a3,
        anchor="mm",
        tracking=4,
    )


def false_discovery(cv: Canvas, sc: Scene, t: float, ctx: Ctx) -> None:
    y = header(cv, sc, t)
    p = sc.spec.params
    tv, null = abs(ctx.v(p["t_claim"])), ctx.v(p["null_claim"])
    top = y + 60
    scale = (W - 160) / 5.0
    for i, (label, v, c) in enumerate(
        (
            ("WEEK OF MONTH, |t|", tv, PALETTE.gold),
            ("BEST BY CHANCE, 95%", null, PALETTE.faint),
        )
    ):
        s = ease_out(phase(t, 0.5 + 0.4 * i, 1.0))
        yy = top + i * 132
        cv.text(L, yy, label, "bold", 24, PALETTE.muted, s, tracking=3)
        cv.rect(L, yy + 40, L + scale * v * s, yy + 100, c, s, r=6)
        cv.text(
            L + scale * v * s + 16,
            yy + 70,
            f"{v:.2f}",
            "mono",
            40,
            PALETTE.text,
            s,
            anchor="lm",
        )
    a, dy = appear(t, 1.8)
    cv.text(L, top + 290 + dy, ctx.f(p["p_tpl"]), "mono_medium", 32, PALETTE.text, a)
    cv.text(
        L,
        top + 336 + dy,
        "cleared the permutation test",
        "medium",
        30,
        PALETTE.green,
        a,
    )
    a2, dy2 = appear(t, 2.8)
    sc_ = 1.0 + 0.25 * (1 - ease_back(phase(t, 2.8, 0.5)))
    cx, cy = CX, top + 480 + dy2
    cv.outline(
        cx - 300 * sc_,
        cy - 52 * sc_,
        cx + 300 * sc_,
        cy + 52 * sc_,
        PALETTE.red,
        a2,
        5,
        r=20,
    )
    cv.text(
        cx,
        cy,
        "FAILED VALIDATION",
        "display",
        round(54 * sc_),
        PALETTE.red,
        a2,
        anchor="mm",
        tracking=3,
    )
    a3, dy3 = appear(t, 3.4)
    cv.text(
        CX,
        cy + 110 + dy3,
        ctx.f(p["wf_tpl"]),
        "mono_medium",
        30,
        PALETTE.muted,
        a3,
        anchor="mt",
    )


# --- 10. verdict -------------------------------------------------------------------------------


def verdict(cv: Canvas, sc: Scene, t: float, ctx: Ctx) -> None:
    a, dy = appear(t, 0.05)
    cv.rect(L, 360 + dy - 4, L + 46 * a, 360 + dy, PALETTE.gold, a)
    cv.text(
        L + 62,
        360 + dy,
        "CONCLUSION",
        "bold",
        26,
        PALETTE.gold,
        a,
        anchor="lm",
        tracking=5,
    )
    lines = cv.wrap(sc.lines[0], "display_bold", 80, W - 40)
    g = ease_in_out(phase(t, 0.25, 0.7))
    cv.rect(
        L,
        500,
        L + 8,
        500 + (len(lines) * 94 - 10) * g,
        PALETTE.gold,
        1.0 if g > 0 else 0,
    )
    y = 500.0
    for i, line in enumerate(lines):
        a, dy = appear(t, 0.45 + 0.15 * i, 0.5)
        cv.text(L + 40, y + dy, line, "display_bold", 80, PALETTE.text, a)
        y += 94
    a, dy = appear(t, 1.3)
    status = ctx.f(sc.spec.params["status_tpl"])
    w = cv.measure(status, "bold", 28)[0] + 26 * len(status) * 0.12 + 60
    cv.rect(L, y + 60 + dy, L + w, y + 128 + dy, PALETTE.red, 0.14 * a, r=34)
    cv.outline(L, y + 60 + dy, L + w, y + 128 + dy, PALETTE.red, a, 2, r=34)
    cv.text(
        L + 30, y + 94 + dy, status, "bold", 28, PALETTE.red, a, anchor="lm", tracking=3
    )


# --- 11. branding and close -----------------------------------------------------------------------


def outro(cv: Canvas, sc: Scene, t: float, ctx: Ctx) -> None:
    g = ease_in_out(phase(t, 0.1, 0.9))
    cv.text(CX, 560, "AURUM", "display", 170, PALETTE.gold, g, anchor="ms", tracking=24)
    cv.rect(CX - 220 * g, 610, CX + 220 * g, 613, PALETTE.gold, 0.7)
    cv.text(
        CX,
        660,
        "RESEARCH, SHOWN WITH ITS FAILURES",
        "bold",
        24,
        PALETTE.muted,
        g,
        anchor="mt",
        tracking=4,
    )
    a, dy = appear(t, 0.8)
    cv.text(CX, 860 + dy, sc.headline, "display_bold", 76, PALETTE.text, a, anchor="ms")
    a, dy = appear(t, 1.2)
    y = 930 + dy
    for line in cv.wrap(sc.lines[0], "medium", 44, W):
        cv.text(CX, y, line, "medium", 44, PALETTE.muted, a, anchor="mt")
        y += 58
    a, dy = appear(t, 1.8)
    glow = 0.6 + 0.4 * pulse(t)
    cv.text(
        CX,
        1180 + dy,
        ctx.f(sc.spec.params["source_tpl"]),
        "medium",
        28,
        PALETTE.gold,
        a * glow,
        anchor="mt",
    )


# --- replay and equity: only with genuine data ----------------------------------------------------


def replay(cv: Canvas, sc: Scene, t: float, ctx: Ctx) -> None:
    if isinstance(ctx.ev.candles, Unavailable) or isinstance(
        ctx.ev.trades, Unavailable
    ):
        raise RuntimeError(
            "replay scene reached the renderer without candles and trades"
        )
    series: CandleSeries = ctx.ev.candles[0]
    trades = ctx.ev.trades.trades
    header(cv, sc, t)
    first = series.candles[0]
    last = series.candles[-1]
    clock = ReplayClock(first.ts, last.closes_at + timedelta(0), sc.duration * 0.85)
    draw_replay(cv, series, trades, clock, t)


def equity(cv: Canvas, sc: Scene, t: float, ctx: Ctx) -> None:
    if isinstance(ctx.ev.trades, Unavailable):
        raise RuntimeError("equity scene reached the renderer without a trade ledger")
    y = header(cv, sc, t)
    trades = sorted(ctx.ev.trades.trades, key=lambda tr: tr.exit_bar_ts)
    cum, path = 0.0, [0.0]
    for tr in trades:
        cum += tr.r_multiple
        path.append(cum)
    top, bottom = y + 120, y + 640
    lo_v, hi_v = min(path), max(path)
    span = (hi_v - lo_v) or 1.0
    g = ease_in_out(phase(t, 0.4, max(0.5, sc.duration - 1.5)))
    n = max(2, int(len(path) * g))
    pts = [
        (L + i / (len(path) - 1) * W, bottom - (v - lo_v) / span * (bottom - top))
        for i, v in enumerate(path[:n])
    ]
    cv.line(pts, PALETTE.gold, 1.0, 5)
    cv.text(
        L,
        bottom + 40,
        "cumulative R, simulated, in trade order",
        "medium",
        28,
        PALETTE.muted,
    )


def thumbnail(cv: Canvas, ctx: Ctx, tpl: dict[str, str]) -> None:
    """A still for the platform's cover image, built from the same claims."""
    cv.text(
        L,
        186,
        "AURUM",
        "bold",
        30,
        PALETTE.gold,
        anchor="lm",
        region="chrome",
        tracking=9,
    )
    cv.text(L, 330, ctx.f(tpl["kicker_tpl"]), "bold", 28, PALETTE.muted, tracking=3)
    cv.text(L, 640, ctx.f(tpl["stat_tpl"]), "display", 300, PALETTE.green, anchor="ls")
    y = cv.paragraph(
        L, 690, ctx.f(tpl["stat_label_tpl"]), W, "display_bold", 72, PALETTE.text
    )
    cv.rect(L, y + 30, L + 120, y + 38, PALETTE.gold)
    cv.paragraph(
        L, y + 80, ctx.f(tpl["question_tpl"]), W, "display_bold", 72, PALETTE.gold
    )
    cv.text(
        CX,
        1300,
        "BACKTEST · SIMULATED FILLS ON HISTORICAL DATA · NOT LIVE TRADING",
        "semibold",
        20,
        PALETTE.faint,
        anchor="mm",
        region="chrome",
        tracking=2,
    )


COMPONENTS: dict[str, Callable[[Canvas, Scene, float, Ctx], None]] = {
    "hook": hook,
    "title": title,
    "rule": rule,
    "test": test,
    "exit_counter": exit_counter,
    "r_contribution": r_contribution,
    "distribution": distribution,
    "split_decay": split_decay,
    "cost_impact": cost_impact,
    "gap_condition": gap_condition,
    "false_discovery": false_discovery,
    "verdict": verdict,
    "outro": outro,
    "replay": replay,
    "equity": equity,
}
