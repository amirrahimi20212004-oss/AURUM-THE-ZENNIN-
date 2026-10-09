"""P814 profiling — what the best and the worst trades look like in advance.

The brief asks two questions that sound symmetric and are not:

    If only the best trades were taken, what do they look like?
    If only the worst trades were avoided, how much improvement results?

They are asymmetric because the payoff is. A one-R stop bounds the loss
and nothing bounds the win, so "the worst trades" is a class holding
three quarters of the population and "the best trades" is a class
holding a twentieth. Avoiding the worst and selecting the best are the
same prediction problem seen from opposite ends, and this module treats
them as one problem measured twice.

Two information measures are computed for every feature, and both are
computed against a null.

**Information value**, the credit-scoring statistic, sums
(p_good - p_bad) * ln(p_good / p_bad) over bins. It is scale-free and
it is what a practitioner would reach for.

**Mutual information** in bits, between the binned feature and the
outcome class.

Both are non-negative by construction and both rise with the number of
bins and fall with sample size, which means *every* feature scores
above zero on any finite sample and a raw ranking of them is a ranking
of noise. P812 found sixteen of seventeen apparent discoveries were an
artefact of exactly this kind of unchecked statistic. So each measure
is also computed under a month-block shuffle of the outcome - which
destroys the link and keeps the serial structure - and what is reported
is the excess over the null mean, together with the null's own spread.
A feature whose excess is inside the null spread is reported as
carrying no information, however large its raw score.

Everything is estimated on discovery. The holdout is read once, at the
end, for the profiles that survived.
"""

from __future__ import annotations

import math
import random
from collections import Counter, defaultdict

SEED = 814_0011
NULL_DRAWS = 200
BINS = 10
MIN_BIN = 200

# The outcome classes. Bounded below by the stop and unbounded above, so
# the split is deliberately asymmetric.
ELITE_R = 3.0


def outcome_class(r: float) -> str:
    if r >= ELITE_R:
        return "elite"
    if r <= -1.0 + 1e-9:
        return "stopped"
    return "middling"


def _edges(values: list[float], bins: int = BINS) -> list[float]:
    """Quantile edges, deduplicated, with a hash tie-break never needed.

    A feature with few distinct values collapses to fewer bins rather
    than being forced into ten; forcing it is how P812 accidentally made
    binary flags encode the calendar.
    """
    v = sorted(values)
    if not v:
        return []
    out = []
    for i in range(1, bins):
        x = v[min(len(v) - 1, i * len(v) // bins)]
        if not out or x > out[-1]:
            out.append(x)
    return out


def _bin_of(x: float, edges: list[float]) -> int:
    lo, hi = 0, len(edges)
    while lo < hi:
        mid = (lo + hi) // 2
        if x < edges[mid]:
            hi = mid
        else:
            lo = mid + 1
    return lo


def _iv(labels: list[int], bins: list[int]) -> float:
    good = sum(labels)
    bad = len(labels) - good
    if good < 30 or bad < 30:
        return float("nan")
    g: Counter = Counter()
    b: Counter = Counter()
    for lab, k in zip(labels, bins, strict=True):
        (g if lab else b)[k] += 1
    total = 0.0
    for k in set(g) | set(b):
        pg = (g[k] + 0.5) / good
        pb = (b[k] + 0.5) / bad
        total += (pg - pb) * math.log(pg / pb)
    return total


def _mi(classes: list[str], bins: list[int]) -> float:
    n = len(classes)
    if not n:
        return float("nan")
    joint: Counter = Counter(zip(bins, classes, strict=True))
    px: Counter = Counter(bins)
    py: Counter = Counter(classes)
    total = 0.0
    for (x, y), c in joint.items():
        total += (c / n) * math.log2((c / n) / ((px[x] / n) * (py[y] / n)))
    return total


def _month_blocks(rows) -> list[list[int]]:
    by: dict[str, list[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        by[r["_day"][:7]].append(i)
    return [by[k] for k in sorted(by)]


def screen(rows, feature_names, *, draws: int = NULL_DRAWS,
           seed: int = SEED) -> list[dict]:
    """Information in every feature about the outcome class, net of the null.

    One month-block shuffle is drawn and applied to every feature in the
    same draw, so the null respects the fact that the features are
    measured on a shared and highly correlated calendar.
    """
    classes = [outcome_class(r["_r"]) for r in rows]
    elite = [1 if c == "elite" else 0 for c in classes]
    avoid = [0 if c == "stopped" else 1 for c in classes]
    blocks = _month_blocks(rows)
    rng = random.Random(seed)

    binned: dict[str, list[int]] = {}
    for name in feature_names:
        vals = [r.get(name) for r in rows]
        if any(v is None or isinstance(v, str) for v in vals):
            continue
        distinct = len(set(vals))
        if distinct < 2:
            continue
        edges = _edges(vals, bins=min(BINS, distinct))
        if not edges:
            continue
        binned[name] = [_bin_of(v, edges) for v in vals]

    obs = {name: (_iv(elite, bk), _iv(avoid, bk), _mi(classes, bk))
           for name, bk in binned.items()}

    null_iv_e: dict[str, list[float]] = defaultdict(list)
    null_iv_a: dict[str, list[float]] = defaultdict(list)
    null_mi: dict[str, list[float]] = defaultdict(list)
    order = list(range(len(rows)))
    for _ in range(draws):
        shifted = _block_shuffle(order, blocks, rng)
        ce = [elite[j] for j in shifted]
        ca = [avoid[j] for j in shifted]
        cc = [classes[j] for j in shifted]
        for name, bk in binned.items():
            null_iv_e[name].append(_iv(ce, bk))
            null_iv_a[name].append(_iv(ca, bk))
            null_mi[name].append(_mi(cc, bk))

    def excess(o, null):
        clean = [x for x in null if not math.isnan(x)]
        if math.isnan(o) or not clean:
            return None, None, None
        m = sum(clean) / len(clean)
        sd = math.sqrt(sum((x - m) ** 2 for x in clean) / max(1, len(clean) - 1))
        beat = sum(1 for x in clean if x >= o)
        return (round(o - m, 5), round(sd, 5),
                round((beat + 1) / (len(clean) + 1), 4))

    out = []
    for name in binned:
        ive, iva, mi = obs[name]
        xe, se, pe = excess(ive, null_iv_e[name])
        xa, sa, pa = excess(iva, null_iv_a[name])
        xm, sm, pm = excess(mi, null_mi[name])
        out.append({
            "feature": name,
            "bins": len(set(binned[name])),
            "iv_elite_raw": None if math.isnan(ive) else round(ive, 5),
            "iv_elite_excess": xe, "iv_elite_null_sd": se, "iv_elite_p": pe,
            "iv_avoid_raw": None if math.isnan(iva) else round(iva, 5),
            "iv_avoid_excess": xa, "iv_avoid_null_sd": sa, "iv_avoid_p": pa,
            "mi_bits_raw": None if math.isnan(mi) else round(mi, 6),
            "mi_bits_excess": xm, "mi_null_sd": sm, "mi_p": pm,
        })
    out.sort(key=lambda r: -(r["mi_bits_excess"] or -9))
    return out


def _block_shuffle(order, blocks, rng) -> list[int]:
    """Permute whole months, keeping each month's internal order."""
    perm = list(blocks)
    rng.shuffle(perm)
    out = []
    for blk in perm:
        out.extend(blk)
    # the shuffled labels are read positionally, so pad to length
    return out + order[len(out):]


def contrast_profile(rows, feature_names, *, label="elite") -> list[dict]:
    """How the class differs from the rest, feature by feature.

    Reported as a standardised difference so features on different
    scales can be compared, and with the raw means so the reader can
    see what the standardisation hid.
    """
    if label == "elite":
        member = [outcome_class(r["_r"]) == "elite" for r in rows]
    else:
        member = [outcome_class(r["_r"]) == "stopped" for r in rows]
    out = []
    for name in feature_names:
        a = [r[name] for r, m in zip(rows, member, strict=True)
             if m and isinstance(r.get(name), (int, float))]
        b = [r[name] for r, m in zip(rows, member, strict=True)
             if not m and isinstance(r.get(name), (int, float))]
        if len(a) < 100 or len(b) < 100:
            continue
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        va = sum((x - ma) ** 2 for x in a) / max(1, len(a) - 1)
        vb = sum((x - mb) ** 2 for x in b) / max(1, len(b) - 1)
        pooled = math.sqrt((va * (len(a) - 1) + vb * (len(b) - 1))
                           / max(1, len(a) + len(b) - 2))
        se = math.sqrt(va / len(a) + vb / len(b))
        out.append({
            "feature": name,
            "class_mean": round(ma, 5),
            "rest_mean": round(mb, 5),
            "standardised_difference": round((ma - mb) / pooled, 4)
            if pooled else None,
            "t": round((ma - mb) / se, 3) if se else None,
            "n_class": len(a),
        })
    out.sort(key=lambda r: -abs(r["standardised_difference"] or 0))
    return out


def categorical_profile(rows, name: str) -> list[dict]:
    """Outcome by category, for the features that are shapes not numbers."""
    by: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        v = r.get(name)
        if isinstance(v, str) and v:
            by[v].append(r["_r"])
    out = []
    for k, v in sorted(by.items()):
        if len(v) < MIN_BIN:
            continue
        m = sum(v) / len(v)
        sd = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))
        out.append({
            "category": k, "n": len(v), "expectancy": round(m, 5),
            "se": round(sd / math.sqrt(len(v)), 5),
            "t": round(m / (sd / math.sqrt(len(v))), 3) if sd else None,
            "elite_rate": round(
                sum(1 for x in v if x >= ELITE_R) / len(v), 4),
            "stop_rate": round(
                sum(1 for x in v if x <= -1.0 + 1e-9) / len(v), 4),
        })
    out.sort(key=lambda r: -r["expectancy"])
    return out


def oracle_bounds(rows) -> dict:
    """What perfect foresight would be worth, as a ceiling on any filter.

    Not achievable and not meant to be. It is here because a filter that
    recovers two per cent of a ceiling is a different object from one
    that recovers sixty, and without the ceiling neither number means
    anything.
    """
    rs = [r["_r"] for r in rows]
    n = len(rs)
    base = sum(rs) / n
    kept = [x for x in rs if x > -1.0 + 1e-9]
    elite = [x for x in rs if x >= ELITE_R]
    srt = sorted(rs, reverse=True)
    top10 = srt[: max(1, n // 10)]
    return {
        "trades": n,
        "baseline_expectancy": round(base, 5),
        "if_every_stop_were_avoided": round(sum(kept) / len(kept), 5),
        "share_that_would_remain": round(len(kept) / n, 4),
        "if_only_elite_were_taken": round(sum(elite) / len(elite), 5)
        if elite else None,
        "elite_share": round(len(elite) / n, 4),
        "if_only_the_top_decile_were_taken": round(sum(top10) / len(top10), 5),
        "note": (
            "these are the ceilings a perfect classifier would reach. "
            "Every filter below is scored as the fraction of the gap "
            "between the baseline and the relevant ceiling that it "
            "actually recovers, out of sample."
        ),
    }
