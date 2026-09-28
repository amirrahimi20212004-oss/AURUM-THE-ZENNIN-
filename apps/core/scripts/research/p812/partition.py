"""P812 partition — where the money actually sits, feature by feature.

Phases two, three and four of the brief share one machine. A feature
cuts the trades into ordered buckets; every bucket reports the same
dozen quantities; and the difference between the top bucket and the
bottom one, together with the monotonicity of the whole ladder, is the
signal. Losers and rare winners are not separate analyses but separate
columns of the same table.

**Buckets are formed within instrument, not across it.** A five-minute
opening range is three times wider on SOXL than on QQQ, so a global
decile of `or_width_pct` is mostly a decile of which ticker it is. The
question the brief asks - which market *states* hold the edge - is a
question about a relative reading, so each instrument's trades are cut
into deciles of that instrument's own distribution and the deciles are
then pooled. Features that are already trailing percentiles are
unaffected by this, which is a useful consistency check: they should
give the same answer either way.

Two statistics are carried for every feature. The **top-minus-bottom**
difference is what a trader would feel. The **Spearman correlation**
between bucket rank and expectancy is what says whether the ladder is
ordered rather than merely having two odd ends, and a feature whose
extremes differ but whose middle is noise should not be believed.
"""

from __future__ import annotations

import math
from collections import defaultdict

COST_RUNGS = (0.0, 1.0, 3.0, 5.0)


def mean(v) -> float:
    v = list(v)
    return sum(v) / len(v) if v else float("nan")


def _finite(rows, feature):
    return [r for r in rows if isinstance(r.get(feature), (int, float))
            and math.isfinite(r[feature])]


# Ties must not be broken by position. An earlier version of this
# function sorted on (value, index), which for a binary feature spreads
# the zeros across nine buckets in chronological order - so the ladder
# of `regime_bear` or `cal_is_opex` silently became a ladder of *time*,
# and every crisis year landed in the bottom bucket. The tie-break is
# therefore a deterministic hash of the trade's identity: reproducible,
# independent of date, and independent of outcome.
def _jitter(row) -> float:
    h = hash((row["_symbol"], row["_day"], "p812")) & 0xFFFFFFFF
    return h / 0xFFFFFFFF


def distinct_values(rows, feature, cap=32) -> int:
    seen = set()
    for r in rows:
        v = r.get(feature)
        if isinstance(v, (int, float)) and math.isfinite(v):
            seen.add(round(v, 10))
            if len(seen) > cap:
                return cap + 1
    return len(seen)


def bucketize(rows, feature, k=10, scope="instrument"):
    """Assign each row a bucket 0..k-1 of `feature`. Returns (row, bucket).

    Buckets are equal-count within each instrument. Where several trades
    share a feature value the order among them is decided by a hash of
    the trade rather than by its position, so that a low-cardinality
    feature cannot smuggle the calendar into its ladder.
    """
    usable = _finite(rows, feature)
    if not usable:
        return []
    out = []
    groups = defaultdict(list)
    if scope == "instrument":
        for r in usable:
            groups[r["_symbol"]].append(r)
    else:
        groups["all"] = usable
    for g in groups.values():
        order = sorted(range(len(g)), key=lambda i: (g[i][feature], _jitter(g[i])))
        n = len(order)
        if n < k:
            continue
        for rank, i in enumerate(order):
            out.append((g[i], min(k - 1, rank * k // n)))
    return out


LOW_CARDINALITY = 4


def ordered_groups(rows, feature, k=10, scope="instrument"):
    """The ordered slots a feature's trades fall into.

    A continuous feature gives k equal-count buckets within instrument.
    A feature with four or fewer distinct values gives one slot per
    value, ordered by the value, because equal-count buckets of a flag
    are not a partition of anything. Both shapes are read the same way
    by everything downstream: slot 0 is the low end, slot -1 the high.
    """
    if distinct_values(rows, feature, LOW_CARDINALITY) <= LOW_CARDINALITY:
        groups: dict[float, list] = defaultdict(list)
        for r in _finite(rows, feature):
            groups[round(r[feature], 10)].append(r)
        return [groups[v] for v in sorted(groups)]
    slots: list[list] = [[] for _ in range(k)]
    for r, b in bucketize(rows, feature, k, scope):
        slots[b].append(r)
    return slots


def categorical(rows, feature, *, cost_bps=0.0) -> dict:
    """A feature with few distinct values is a grouping, not a ladder.

    Cutting a binary flag into ten equal-count buckets is meaningless
    whatever the tie-break; such features are compared as groups.
    """
    groups: dict[float, list] = defaultdict(list)
    for r in _finite(rows, feature):
        groups[round(r[feature], 10)].append(r)
    total_r = sum(r["_r"] for r in _finite(rows, feature))
    total_t = sum(1 for r in _finite(rows, feature) if r["_exit"] == "target")
    table = []
    for v, g in sorted(groups.items()):
        if len(g) < 30:
            continue
        d = describe(g, total_r=total_r or None, total_targets=total_t or None)
        d["value"] = v
        d["share_of_trades"] = round(len(g) / max(1, sum(len(x) for x in groups.values())), 4)
        table.append(d)
    if len(table) < 2:
        return {"feature": feature, "usable": False}
    hi = max(table, key=lambda t: t["expectancy"])
    lo = min(table, key=lambda t: t["expectancy"])
    return {
        "feature": feature,
        "usable": True,
        "kind": "categorical",
        "levels": len(table),
        "table": table,
        "best_value": hi["value"],
        "worst_value": lo["value"],
        "spread": round(hi["expectancy"] - lo["expectancy"], 5),
    }


def drawdown(values) -> float:
    """Deepest peak-to-trough fall of the running sum, in R."""
    peak = run = worst = 0.0
    for v in values:
        run += v
        peak = max(peak, run)
        worst = min(worst, run - peak)
    return worst


def describe(rows, *, total_r=None, total_targets=None) -> dict:
    """Everything one bucket reports."""
    n = len(rows)
    if not n:
        return {"n": 0}
    rs = [r["_r"] for r in rows]
    wins = [x for x in rs if x > 0]
    losses = [x for x in rs if x <= 0]
    closes = [r["_r"] for r in rows if r["_exit"] == "close"]
    targets = sum(1 for r in rows if r["_exit"] == "target")
    stops = sum(1 for r in rows if r["_exit"] == "stop")
    tail = sorted(rs)[: max(1, n // 20)]
    burden = [(r["_entry"] / r["_risk"]) / 1e4 for r in rows]
    m = mean(rs)
    b = mean(burden)
    return {
        "n": n,
        "expectancy": round(m, 5),
        "sum_r": round(sum(rs), 2),
        "win_rate": round(len(wins) / n, 4),
        "target_rate": round(targets / n, 5),
        "stop_rate": round(stops / n, 4),
        "close_rate": round(len(closes) / n, 4),
        "close_exit_mean": round(mean(closes), 5) if closes else None,
        "close_exit_contribution": round(sum(closes) / n, 5) if closes else 0.0,
        "target_contribution": round(10.0 * targets / n, 5),
        "stop_contribution": round(-1.0 * stops / n, 5),
        "payoff_ratio": round(mean(wins) / -mean(losses), 4) if wins and losses else None,
        "mean_bars": round(mean(r["_bars"] for r in rows), 2),
        "median_stop_pct": round(sorted(r["stop_pct"] for r in rows)[n // 2], 4),
        "drawdown_r": round(drawdown(rs), 2),
        "worst_5pct_mean": round(mean(tail), 4),
        "share_of_total_r": round(sum(rs) / total_r, 4) if total_r else None,
        "share_of_targets": round(targets / total_targets, 4) if total_targets else None,
        "share_of_trades": None,
        "burden_per_bp": round(b, 6),
        "net_at_bps": {f"{c:g}": round(m - c * b, 5) for c in COST_RUNGS},
        "breakeven_bps": round(m / b, 3) if b > 0 else None,
    }


def _spearman(xs, ys) -> float:
    n = len(xs)
    if n < 3:
        return float("nan")
    def ranks(v):
        order = sorted(range(n), key=lambda i: v[i])
        out = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and v[order[j + 1]] == v[order[i]]:
                j += 1
            avg = (i + j) / 2.0
            for k in range(i, j + 1):
                out[order[k]] = avg
            i = j + 1
        return out
    rx, ry = ranks(xs), ranks(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    dx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    dy = math.sqrt(sum((b - my) ** 2 for b in ry))
    return num / (dx * dy) if dx and dy else float("nan")


def ladder(rows, feature, *, k=10, scope="instrument") -> dict:
    """One feature's ordered table and its two headline statistics."""
    slots = ordered_groups(rows, feature, k, scope)
    pairs = [(r, b) for b, g in enumerate(slots) for r in g]
    if not pairs:
        return {"feature": feature, "usable": False}
    k = len(slots)
    total_r = sum(r["_r"] for r, _ in pairs)
    total_targets = sum(1 for r, _ in pairs if r["_exit"] == "target")
    buckets: dict[int, list] = defaultdict(list)
    for r, b in pairs:
        buckets[b].append(r)
    table = []
    for b in range(k):
        got = buckets.get(b, [])
        d = describe(got, total_r=total_r or None,
                     total_targets=total_targets or None)
        d["bucket"] = b
        d["share_of_trades"] = round(len(got) / len(pairs), 4) if pairs else None
        d["value_lo"] = round(min((r[feature] for r in got), default=float("nan")), 5)
        d["value_hi"] = round(max((r[feature] for r in got), default=float("nan")), 5)
        table.append(d)
    live = [t for t in table if t["n"] >= 30]
    if len(live) < 2:
        return {"feature": feature, "usable": False}
    top, bot = table[k - 1], table[0]
    # A two-level flag has a difference but no ordering to speak of, so
    # its Spearman is left undefined rather than set to a spurious 1.0.
    spear = (
        _spearman([t["bucket"] for t in live], [t["expectancy"] for t in live])
        if len(live) >= 3 else float("nan")
    )
    # The difference's standard error, from the two buckets' own spreads.
    def se(t, got):
        rs = [r["_r"] for r in got]
        if len(rs) < 2:
            return float("nan")
        m = sum(rs) / len(rs)
        v = sum((x - m) ** 2 for x in rs) / (len(rs) - 1)
        return math.sqrt(v / len(rs))
    se_top = se(top, buckets[k - 1])
    se_bot = se(bot, buckets[0])
    diff = top["expectancy"] - bot["expectancy"]
    se_diff = math.sqrt(se_top ** 2 + se_bot ** 2)
    return {
        "feature": feature,
        "usable": True,
        "scope": scope,
        "buckets": k,
        "n": len(pairs),
        "table": table,
        "top_minus_bottom": round(diff, 5),
        "t_top_minus_bottom": round(diff / se_diff, 3) if se_diff else None,
        "spearman": round(spear, 4) if spear == spear else None,
        "kind": "categorical" if k <= LOW_CARDINALITY else "ladder",
        "monotone_steps": sum(
            1 for i in range(1, len(live))
            if live[i]["expectancy"] >= live[i - 1]["expectancy"]),
        "monotone_of": len(live) - 1,
        "target_rate_top": top["target_rate"],
        "target_rate_bottom": bot["target_rate"],
        "stop_rate_top": top["stop_rate"],
        "stop_rate_bottom": bot["stop_rate"],
        "drawdown_top": top["drawdown_r"],
        "drawdown_bottom": bot["drawdown_r"],
        "net3_top": top["net_at_bps"]["3"],
        "net3_bottom": bot["net_at_bps"]["3"],
    }


def survey(rows, names, *, k=10, scope="instrument") -> list[dict]:
    """Every feature's ladder, ordered by the strength of its ordering."""
    out = [ladder(rows, f, k=k, scope=scope) for f in names]
    out = [o for o in out if o.get("usable")]
    out.sort(key=lambda o: -abs(o.get("t_top_minus_bottom") or 0.0))
    return out
