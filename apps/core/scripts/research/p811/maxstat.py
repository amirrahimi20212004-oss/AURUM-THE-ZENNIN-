"""P811 multiplicity — is the best cell of the map better than the best
cell of a map with nothing in it?

Four hundred and sixty-eight cells are enumerated and the top of the
list is reported. The top of a list that long is high whether or not
anything is there, so the leaderboard needs a null: what does the
maximum of this same grid look like when the edge is removed and
nothing else is?

The null is a month-block sign flip. Every trade in a calendar month
has its return negated together, and the same flip is applied to every
cell of the grid at once. That destroys the edge - a symmetric month
contributes zero in expectation - while leaving intact the two things
that would otherwise fake significance: the serial structure inside a
month, and the fact that thirty-six instruments and six bar sizes move
together. A grid of correlated cells has a smaller effective number of
independent tests than its cell count, and this null finds that number
rather than assuming it.

The arithmetic is cheap because a cell's permuted mean is a signed sum
of its own monthly subtotals, so each cell is one pass over its months
rather than over its trades.
"""

from __future__ import annotations

import random

SEED = 811_2026
DRAWS = 20_000


def prepare(cells: list[dict]) -> tuple[list[str], list[dict]]:
    """The calendar months the grid spans, and the cells that carry them."""
    live = [c for c in cells if c.get("measured") and c.get("monthly")]
    months = sorted({m for c in live for m in c["monthly"]})
    return months, live


def run(cells: list[dict], *, draws: int = DRAWS, seed: int = SEED) -> dict:
    months, live = prepare(cells)
    if len(live) < 2 or len(months) < 12:
        return {"ran": False, "cells": len(live), "months": len(months)}

    index = {m: i for i, m in enumerate(months)}
    # Per cell: the monthly subtotals in a fixed month order, the trade
    # count, and the standard error the t-statistic is divided by. The
    # standard error is held at its observed value, which is the usual
    # studentized permutation: the flip is of the sign of the effect,
    # not of the dispersion around it.
    packed = []
    for c in live:
        sums = [0.0] * len(months)
        for m, (s, _n) in c["monthly"].items():
            sums[index[m]] = s
        se = (c["ci95"][1] - c["ci95"][0]) / 3.92
        packed.append((sums, c["trades"], se if se > 0 else 1e-9, c))

    observed_mean = max(c["expectancy"] for c in live)
    observed_t = max(c["expectancy"] / p[2] for c, p in
                     zip(live, packed, strict=False))

    rng = random.Random(seed)
    beats_mean = beats_t = 0
    null_max_mean: list[float] = []
    null_max_t: list[float] = []
    per_cell = [0] * len(packed)
    for _ in range(draws):
        flip = [1.0 if rng.getrandbits(1) else -1.0 for _ in months]
        best_mean = -9.0
        best_t = -9.0
        for i, (sums, n, se, _c) in enumerate(packed):
            total = 0.0
            for j, s in enumerate(sums):
                if s:
                    total += flip[j] * s
            m = total / n
            if m > best_mean:
                best_mean = m
            t = m / se
            if t > best_t:
                best_t = t
            if m >= _c["expectancy"]:
                per_cell[i] += 1
        null_max_mean.append(best_mean)
        null_max_t.append(best_t)
        beats_mean += best_mean >= observed_mean
        beats_t += best_t >= observed_t

    for i, (_s, _n, _se, c) in enumerate(packed):
        c["permutation_p"] = round((per_cell[i] + 1) / (draws + 1), 5)

    null_max_mean.sort()
    null_max_t.sort()
    return {
        "ran": True,
        "cells": len(live),
        "months": len(months),
        "draws": draws,
        "null": "month-block sign flip, the same flip applied to every cell",
        "observed_best_expectancy": round(observed_mean, 6),
        "observed_best_t": round(observed_t, 4),
        "null_best_expectancy_median": round(
            null_max_mean[draws // 2], 6),
        "null_best_expectancy_p95": round(
            null_max_mean[int(0.95 * draws)], 6),
        "null_best_t_median": round(null_max_t[draws // 2], 4),
        "null_best_t_p95": round(null_max_t[int(0.95 * draws)], 4),
        "p_family_wise_expectancy": round((beats_mean + 1) / (draws + 1), 5),
        "p_family_wise_t": round((beats_t + 1) / (draws + 1), 5),
        "cells_surviving_family_wise": sum(
            1 for c in live
            if c["expectancy"] / ((c["ci95"][1] - c["ci95"][0]) / 3.92 or 1e-9)
            >= null_max_t[int(0.95 * draws)]
        ),
        "cells_with_permutation_p_under_05": sum(
            1 for c in live if c.get("permutation_p", 1.0) < 0.05),
    }
