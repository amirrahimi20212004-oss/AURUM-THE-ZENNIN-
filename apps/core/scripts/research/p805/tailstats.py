"""Statistics for comparing a small group against a large one.

Two populations of very unequal size (120 against 4,454) and several
dozen features is a setting that manufactures findings. Three defences
are built in here rather than bolted on:

  1. A rank test that makes no distributional assumption, since the
     features are skewed and bounded in different ways.
  2. An effect size with a confidence interval, so a difference that is
     significant and tiny cannot be reported as if it were large.
  3. A max-statistic permutation test over the whole feature family, so
     the question "is anything here beyond chance?" is answered once,
     for the family, before any individual feature is believed.

The permutation is exact in the sense that ranks do not change when
group labels are shuffled, so a permuted rank sum is a sum of randomly
chosen precomputed ranks and nothing is approximated twice.
"""

from __future__ import annotations

import bisect
import math
import random
from dataclasses import dataclass

PERMUTATIONS = 20000


def _norm_sf(z: float) -> float:
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def midranks(values: list[float]) -> list[float]:
    """Ranks with ties averaged, in the original order."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        shared = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = shared
        i = j + 1
    return ranks


@dataclass(frozen=True, slots=True)
class Comparison:
    feature: str
    kind: str
    n_tail: int
    n_rest: int
    median_tail: float
    median_rest: float
    mean_tail: float
    mean_rest: float
    cliffs_delta: float
    delta_ci_low: float
    delta_ci_high: float
    z: float
    p_raw: float
    p_bonferroni: float
    p_bh: float
    magnitude: str

    @property
    def survives(self) -> bool:
        """Bonferroni-corrected, and an effect at least small."""
        return self.p_bonferroni < 0.05 and abs(self.cliffs_delta) >= 0.147


def _median(values: list[float]) -> float:
    s = sorted(values)
    n = len(s)
    if n == 0:
        return float("nan")
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


def magnitude_of(delta: float) -> str:
    """Romano et al.'s thresholds for Cliff's delta."""
    a = abs(delta)
    if a < 0.147:
        return "negligible"
    if a < 0.33:
        return "small"
    if a < 0.474:
        return "medium"
    return "large"


def cliffs_delta(tail: list[float], rest: list[float]) -> tuple[float, float, float]:
    """Cliff's delta and a 95% interval, computed without the n1 x n2 matrix.

    delta is P(tail > rest) - P(tail < rest). The variance follows Cliff
    (1993); the row and column dominance means are obtained by binary
    search on the sorted opposite group, so the cost is O(n log n) rather
    than O(n1 n2).
    """
    n1, n2 = len(tail), len(rest)
    if n1 < 2 or n2 < 2:
        return float("nan"), float("nan"), float("nan")
    srest, stail = sorted(rest), sorted(tail)

    row = []
    for x in tail:
        less = bisect.bisect_left(srest, x)
        greater = n2 - bisect.bisect_right(srest, x)
        row.append((less - greater) / n2)
    col = []
    for y in rest:
        less = bisect.bisect_left(stail, y)
        greater = n1 - bisect.bisect_right(stail, y)
        # dominance of tail over this rest value is the mirror image
        col.append((greater - less) / n1)

    d = sum(row) / n1
    s_row = sum((v - d) ** 2 for v in row)
    s_col = sum((v - d) ** 2 for v in col)
    # sum over all pairs of (sign - d)^2, from sum(sign^2) = number of non-ties
    ties = 0
    for x in tail:
        ties += bisect.bisect_right(srest, x) - bisect.bisect_left(srest, x)
    non_ties = n1 * n2 - ties
    s_all = non_ties - n1 * n2 * d * d

    denom = n1 * n2 * (n1 - 1) * (n2 - 1)
    var = (n2 * n2 * s_row + n1 * n1 * s_col - s_all) / denom if denom > 0 else 0.0
    se = math.sqrt(max(var, 0.0))
    return d, max(-1.0, d - 1.959963985 * se), min(1.0, d + 1.959963985 * se)


def mann_whitney_z(
    ranks: list[float], tail_index: list[int], n_total: int, tie_term: float
) -> float:
    """Normal-approximation z for the rank-sum of the tail group."""
    n1 = len(tail_index)
    n2 = n_total - n1
    if n1 < 1 or n2 < 1:
        return 0.0
    rank_sum = sum(ranks[i] for i in tail_index)
    mu = n1 * (n_total + 1) / 2.0
    var = n1 * n2 / 12.0 * (n_total + 1 - tie_term)
    if var <= 0:
        return 0.0
    return (rank_sum - mu) / math.sqrt(var)


def tie_correction(values: list[float]) -> float:
    """The sum-of-cubed-tie-lengths term in the rank-sum variance."""
    n = len(values)
    if n < 2:
        return 0.0
    s = sorted(values)
    total = 0
    i = 0
    while i < n:
        j = i
        while j + 1 < n and s[j + 1] == s[i]:
            j += 1
        t = j - i + 1
        if t > 1:
            total += t**3 - t
        i = j + 1
    return total / (n * (n - 1)) if n > 1 else 0.0


def benjamini_hochberg(p_values: list[float]) -> list[float]:
    """BH-adjusted p-values, monotone, in the original order."""
    m = len(p_values)
    order = sorted(range(m), key=lambda i: p_values[i])
    adjusted = [0.0] * m
    running = 1.0
    for rank in range(m - 1, -1, -1):
        i = order[rank]
        running = min(running, p_values[i] * m / (rank + 1))
        adjusted[i] = min(1.0, running)
    return adjusted


def compare_all(
    columns: dict[str, list[float]],
    kinds: dict[str, str],
    tail_index: list[int],
    n_total: int,
) -> tuple[list[Comparison], dict[str, float]]:
    """Every feature at once, with the family-wise permutation test."""
    names = sorted(columns)
    tail_set = set(tail_index)
    rest_index = [i for i in range(n_total) if i not in tail_set]

    ranked: dict[str, list[float]] = {}
    ties: dict[str, float] = {}
    raw: list[float] = []
    rows: list[dict[str, object]] = []

    for name in names:
        values = columns[name]
        ranked[name] = midranks(values)
        ties[name] = tie_correction(values)
        z = mann_whitney_z(ranked[name], tail_index, n_total, ties[name])
        tail_v = [values[i] for i in tail_index]
        rest_v = [values[i] for i in rest_index]
        d, lo, hi = cliffs_delta(tail_v, rest_v)
        p = 2.0 * _norm_sf(abs(z))
        raw.append(p)
        rows.append(
            {
                "name": name,
                "z": z,
                "p": p,
                "d": d,
                "lo": lo,
                "hi": hi,
                "tail_v": tail_v,
                "rest_v": rest_v,
            }
        )

    bh = benjamini_hochberg(raw)
    m = len(names)
    out = [
        Comparison(
            feature=str(r["name"]),
            kind=kinds[str(r["name"])],
            n_tail=len(tail_index),
            n_rest=len(rest_index),
            median_tail=_median(r["tail_v"]),  # type: ignore[arg-type]
            median_rest=_median(r["rest_v"]),  # type: ignore[arg-type]
            mean_tail=sum(r["tail_v"]) / len(r["tail_v"]),  # type: ignore[arg-type,operator]
            mean_rest=sum(r["rest_v"]) / len(r["rest_v"]),  # type: ignore[arg-type,operator]
            cliffs_delta=float(r["d"]),  # type: ignore[arg-type]
            delta_ci_low=float(r["lo"]),  # type: ignore[arg-type]
            delta_ci_high=float(r["hi"]),  # type: ignore[arg-type]
            z=float(r["z"]),  # type: ignore[arg-type]
            p_raw=float(r["p"]),  # type: ignore[arg-type]
            p_bonferroni=min(1.0, float(r["p"]) * m),  # type: ignore[arg-type]
            p_bh=bh[k],
            magnitude=magnitude_of(float(r["d"])),  # type: ignore[arg-type]
        )
        for k, r in enumerate(rows)
    ]

    family = permutation_family(ranked, ties, tail_index, n_total, names)
    return out, family


def permutation_family(
    ranked: dict[str, list[float]],
    ties: dict[str, float],
    tail_index: list[int],
    n_total: int,
    names: list[str],
    *,
    permutations: int = PERMUTATIONS,
    seed: int = 20260925,
) -> dict[str, float]:
    """Is anything in this family beyond chance?

    Shuffling the group labels leaves every feature's ranks untouched, so
    a permuted test statistic is a rank sum over a random subset. The
    null distribution of the largest |z| across all features is what a
    fishing expedition would produce; the observed largest |z| is scored
    against it. This answers the family's question once, before any
    single feature is believed.
    """
    n1 = len(tail_index)
    n2 = n_total - n1
    observed = max(
        abs(mann_whitney_z(ranked[n], tail_index, n_total, ties[n])) for n in names
    )
    mu = n1 * (n_total + 1) / 2.0
    scale = {n: math.sqrt(n1 * n2 / 12.0 * (n_total + 1 - ties[n])) for n in names}
    rng = random.Random(seed)
    pool = list(range(n_total))
    at_least = 0
    for _ in range(permutations):
        pick = rng.sample(pool, n1)
        best = 0.0
        for n in names:
            sd = scale[n]
            if sd <= 0:
                continue
            total = sum(map(ranked[n].__getitem__, pick))
            z = abs((total - mu) / sd)
            if z > best:
                best = z
        if best >= observed:
            at_least += 1
    return {
        "features": len(names),
        "permutations": permutations,
        "observed_max_abs_z": observed,
        "p_family": (at_least + 1) / (permutations + 1),
    }


def proportion_test(
    tail_hits: int, n_tail: int, rest_hits: int, n_rest: int
) -> dict[str, float]:
    """Difference in proportions, with Wilson intervals and Cohen's h."""
    p1 = tail_hits / n_tail if n_tail else float("nan")
    p2 = rest_hits / n_rest if n_rest else float("nan")
    pooled = (tail_hits + rest_hits) / (n_tail + n_rest)
    se = math.sqrt(pooled * (1 - pooled) * (1 / n_tail + 1 / n_rest))
    z = (p1 - p2) / se if se > 0 else 0.0
    h = 2 * math.asin(math.sqrt(p1)) - 2 * math.asin(math.sqrt(p2))

    def wilson(hits: int, n: int) -> tuple[float, float]:
        if n == 0:
            return float("nan"), float("nan")
        z0 = 1.959963985
        p = hits / n
        d = 1 + z0 * z0 / n
        c = p + z0 * z0 / (2 * n)
        s = z0 * math.sqrt(p * (1 - p) / n + z0 * z0 / (4 * n * n))
        return (c - s) / d, (c + s) / d

    lo1, hi1 = wilson(tail_hits, n_tail)
    lo2, hi2 = wilson(rest_hits, n_rest)
    return {
        "p_tail": p1,
        "p_tail_ci": [lo1, hi1],
        "p_rest": p2,
        "p_rest_ci": [lo2, hi2],
        "difference": p1 - p2,
        "cohens_h": h,
        "z": z,
        "p_value": 2.0 * _norm_sf(abs(z)),
    }
