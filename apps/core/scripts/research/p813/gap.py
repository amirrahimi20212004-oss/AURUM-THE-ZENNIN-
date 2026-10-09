"""P813 gap intelligence — the one thing P812 could not kill.

P812 searched eighty pre-trade variables and exactly one condition came
through every holdout: the morning opened on a large overnight gap. This
module takes that finding apart. It does not look for new variables and
it does not touch the rule; it asks what *shape* the gap relationship
has, because the shape decides whether the finding is usable.

A monotone relationship and a threshold relationship imply completely
different things. If expectancy rises continuously with gap size, then
gap is a ranking variable and any cut is arbitrary. If there is a cliff,
then there is a right answer to "how big is big enough" and it can be
stated. If the curve saturates, then beyond some point a larger gap buys
nothing and the extra selectivity is wasted.

**Eight normalisations, because "large" has no meaning on its own.** A
0.4% gap is enormous on TLT and ordinary on SOXL. Each denominator asks
a different question: against ATR, is this large for this instrument's
recent range? against the opening range, is the overnight move large
compared with what the session's first five minutes did? against the
previous week, is it large compared with the recent regime? The eight
are reported side by side and the disagreements between them matter as
much as the agreements.

**Signed, because a gap up and a gap down are not the same event.** The
rule is direction-agnostic - it takes whatever the opening bar says -
but the market is not. Up and down are measured separately throughout
and pooled only where they agree.
"""

from __future__ import annotations

import math
from collections import defaultdict

# The eight normalisations the brief names. Each is a ratio whose
# numerator is the gap and whose denominator is a different reading of
# "what counts as large here". All are computed from fields the P812
# feature layer already produced, so nothing new is fetched and nothing
# new can leak.
NORMALISERS = {
    "gap_abs_pct": "raw magnitude, percent of previous close",
    "gap_rank252": "percentile against this instrument's own trailing year",
    "gap_vs_atr": "against the 14-day average true range",
    "gap_vs_rv": "against 20-day realised volatility",
    "gap_vs_or": "against this morning's opening range width",
    "gap_vs_prev_day": "against yesterday's whole range",
    "gap_vs_prev_week": "against the previous week's range",
    "gap_vs_overnight_vol": "against the 20-day volatility of gaps themselves",
}


def derive(rows) -> None:
    """Attach the derived gap normalisations to every row, in place.

    Every denominator is a trailing quantity or this morning's opening
    bar, so each ratio is knowable at 09:35 exactly as its parts are.
    `gap_vs_or` is the only one that uses same-day information, and the
    opening range has closed by the time the entry is taken.
    """
    for r in rows:
        g = abs(r.get("gap_pct", float("nan")))
        r["gap_vs_rv"] = _ratio(g, r.get("rv20"))
        r["gap_vs_or"] = _ratio(g, r.get("or_width_pct"))
        r["gap_vs_prev_day"] = _ratio(g, r.get("prev_day_range_pct"))
        r["gap_vs_prev_week"] = _ratio(g, r.get("prev_week_range_pct"))
        r["gap_vs_overnight_vol"] = _ratio(g, r.get("overnight_vol20"))
        # Signed views. The rule does not care which way the gap went;
        # this asks whether the market does.
        gp = r.get("gap_pct", float("nan"))
        r["gap_up"] = gp if _finite(gp) and gp > 0 else float("nan")
        r["gap_down"] = -gp if _finite(gp) and gp < 0 else float("nan")
        r["gap_is_up"] = 1.0 if _finite(gp) and gp > 0 else 0.0


def _finite(x) -> bool:
    return isinstance(x, (int, float)) and math.isfinite(x)


def _ratio(num, den) -> float:
    if not _finite(num) or not _finite(den) or den <= 0:
        return float("nan")
    return num / den


def mean(v) -> float:
    v = list(v)
    return sum(v) / len(v) if v else float("nan")


def net(r, bps: float) -> float:
    """Net R at a friction rung, from the trade's own burden."""
    return r["_r"] - bps * (r["_entry"] / r["_risk"]) / 1e4


def quantile_ladder(rows, feature, *, k=10, cost_bps=0.0, min_n=100) -> dict:
    """Equal-count buckets within instrument, pooled, with the full metric set.

    Cutting within instrument is what makes "large gap" mean the same
    thing on TLT and on SOXL. Ties break on a hash of the trade rather
    than on position, so a feature with repeated values cannot smuggle
    the calendar into its ladder - the bug that cost P812 sixteen of
    seventeen apparent discoveries.
    """
    usable = [r for r in rows if _finite(r.get(feature))]
    if len(usable) < k * min_n // 2:
        return {"feature": feature, "usable": False, "n": len(usable)}
    groups: dict[str, list] = defaultdict(list)
    for r in usable:
        groups[r["_symbol"]].append(r)
    slots: list[list] = [[] for _ in range(k)]
    for g in groups.values():
        if len(g) < k:
            continue
        g.sort(key=lambda r: (r[feature], _jitter(r)))
        n = len(g)
        for rank, r in enumerate(g):
            slots[min(k - 1, rank * k // n)].append(r)
    table = []
    for b, got in enumerate(slots):
        if not got:
            continue
        vals = [net(r, cost_bps) for r in got]
        gross = [r["_r"] for r in got]
        table.append({
            "bucket": b,
            "n": len(got),
            "lo": round(min(r[feature] for r in got), 5),
            "hi": round(max(r[feature] for r in got), 5),
            "expectancy": round(mean(vals), 5),
            "gross": round(mean(gross), 5),
            "se": round(_se(vals), 5),
            "t": round(mean(vals) / _se(vals), 3) if _se(vals) else None,
            "win_rate": round(sum(1 for x in gross if x > 0) / len(got), 4),
            "target_rate": round(
                sum(1 for r in got if r["_exit"] == "target") / len(got), 5),
            "stop_rate": round(
                sum(1 for r in got if r["_exit"] == "stop") / len(got), 4),
            "close_rate": round(
                sum(1 for r in got if r["_exit"] == "close") / len(got), 4),
            "close_mean": round(
                mean(r["_r"] for r in got if r["_exit"] == "close"), 4),
            "median_stop_pct": round(
                sorted(r["stop_pct"] for r in got)[len(got) // 2], 4),
            "breakeven_bps": _breakeven(got),
        })
    return {"feature": feature, "usable": True, "buckets": k,
            "n": sum(t["n"] for t in table), "table": table,
            "shape": shape(table)}


def spearman(xs, ys) -> float:
    n = len(xs)
    if n < 3:
        return float("nan")
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys, strict=True))
    dx = math.sqrt(sum((a - mx) ** 2 for a in xs))
    dy = math.sqrt(sum((b - my) ** 2 for b in ys))
    return num / (dx * dy) if dx and dy else float("nan")


def shape(table) -> dict:
    """Is the ladder a slope, a step, a cliff, or a plateau?

    Four questions, each with its own statistic, because they are four
    different claims about the world:

    * **monotone** - does expectancy rise all the way across? Measured by
      the Spearman correlation of bucket index against expectancy and by
      how many of the steps go the right way.
    * **threshold** - is there a split point at which the ladder divides
      into a flat low group and a flat high group? Found by trying every
      split and keeping the one with the largest t between the two
      sides. A real threshold has a big t *and* a low group that is
      itself flat; a slope also produces a large t at its midpoint, so
      the flatness test is what separates the two.
    * **cliff** - is one single step much larger than the rest? Measured
      as the largest step divided by the median step.
    * **saturation** - does the top of the ladder stop rising? Measured
      as the slope across the top half against the slope across the
      bottom half.

    The verdict is deliberately conservative: "slope" unless the
    threshold evidence is strong, because a threshold is the more
    convenient finding and convenience is what this programme keeps
    having to strip back out.
    """
    if len(table) < 4:
        return {"usable": False}
    idx = [t["bucket"] for t in table]
    exp = [t["expectancy"] for t in table]
    n = len(table)

    rho = spearman(idx, exp)
    ups = sum(1 for i in range(1, n) if exp[i] >= exp[i - 1])

    steps = [exp[i] - exp[i - 1] for i in range(1, n)]
    abs_steps = sorted(abs(s) for s in steps)
    med_step = abs_steps[len(abs_steps) // 2] or 1e-9
    biggest = max(range(len(steps)), key=lambda i: abs(steps[i]))
    cliff_ratio = abs(steps[biggest]) / med_step

    # every split into a low group and a high group
    best = None
    for j in range(1, n):
        lo_n = sum(t["n"] for t in table[:j])
        hi_n = sum(t["n"] for t in table[j:])
        if lo_n < 200 or hi_n < 200:
            continue
        lo = sum(t["expectancy"] * t["n"] for t in table[:j]) / lo_n
        hi = sum(t["expectancy"] * t["n"] for t in table[j:]) / hi_n
        v_lo = sum((t["se"] * t["n"]) ** 2 for t in table[:j]) / lo_n ** 2
        v_hi = sum((t["se"] * t["n"]) ** 2 for t in table[j:]) / hi_n ** 2
        sd = math.sqrt(v_lo + v_hi)
        t_split = (hi - lo) / sd if sd else 0.0
        if best is None or abs(t_split) > abs(best["t"]):
            best = {"at_bucket": j, "low_mean": round(lo, 5),
                    "high_mean": round(hi, 5), "t": round(t_split, 3),
                    "low_n": lo_n, "high_n": hi_n}

    # flatness of each side of the best split, as a Spearman within it
    flat_low = flat_high = None
    if best:
        j = best["at_bucket"]
        if j >= 3:
            flat_low = round(spearman(idx[:j], exp[:j]), 3)
        if n - j >= 3:
            flat_high = round(spearman(idx[j:], exp[j:]), 3)

    half = n // 2
    slope_lo = spearman(idx[:half], exp[:half]) if half >= 3 else float("nan")
    slope_hi = spearman(idx[half:], exp[half:]) if n - half >= 3 else float("nan")

    threshold_like = bool(
        best and abs(best["t"]) >= 3.0
        and flat_low is not None and abs(flat_low) < 0.5
        and cliff_ratio >= 2.0
    )
    saturating = bool(
        math.isfinite(slope_lo) and math.isfinite(slope_hi)
        and slope_lo > 0.5 and slope_hi < 0.2
    )
    monotone = bool(math.isfinite(rho) and abs(rho) >= 0.7 and ups >= n - 3)

    if threshold_like:
        verdict = "threshold"
    elif monotone and saturating:
        verdict = "saturating slope"
    elif monotone:
        verdict = "monotone slope"
    elif best and abs(best["t"]) >= 3.0:
        verdict = "two groups, not ordered within them"
    else:
        verdict = "no usable structure"

    return {
        "usable": True,
        "spearman": round(rho, 4) if math.isfinite(rho) else None,
        "monotone_steps": ups,
        "of_steps": n - 1,
        "largest_step_at": biggest + 1,
        "largest_step": round(steps[biggest], 5),
        "cliff_ratio": round(cliff_ratio, 2),
        "best_split": best,
        "spearman_below_split": flat_low,
        "spearman_above_split": flat_high,
        "spearman_bottom_half": round(slope_lo, 3) if math.isfinite(slope_lo) else None,
        "spearman_top_half": round(slope_hi, 3) if math.isfinite(slope_hi) else None,
        "monotone": monotone,
        "threshold_like": threshold_like,
        "saturating": saturating,
        "verdict": verdict,
    }


def _jitter(row) -> float:
    return (hash((row["_symbol"], row["_day"], "p813")) & 0xFFFFFFFF) / 0xFFFFFFFF


def _se(v) -> float:
    v = list(v)
    if len(v) < 2:
        return float("nan")
    m = sum(v) / len(v)
    var = sum((x - m) ** 2 for x in v) / (len(v) - 1)
    return math.sqrt(var / len(v))


def _breakeven(rows) -> float | None:
    """Friction in basis points at which this bucket's net R reaches zero."""
    g = mean(r["_r"] for r in rows)
    b = mean((r["_entry"] / r["_risk"]) / 1e4 for r in rows)
    return round(g / b, 3) if b > 0 else None
