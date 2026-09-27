"""Rank-correlation machinery with family-wise control, for P807.

Every question here has the same shape: does any of a couple of dozen
variables relate to some target? Asked twenty-three times, that question
answers itself in the affirmative by accident, so the family is tested
once before any member is believed.

Ranks do not change when the target is permuted, so each variable's rank
vector is centred once and every permutation costs one dot product. The
null distribution of the largest |rho| across the whole family is what a
fishing expedition produces; the observed largest is scored against it.
"""

from __future__ import annotations

import math
import random
from operator import mul

PERMUTATIONS = 5000


def midranks(values: list[float]) -> list[float]:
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


def centred(values: list[float]) -> tuple[list[float], float]:
    r = midranks(values)
    m = sum(r) / len(r)
    c = [v - m for v in r]
    return c, math.sqrt(sum(v * v for v in c))


def benjamini_hochberg(p_values: list[float]) -> list[float]:
    m = len(p_values)
    order = sorted(range(m), key=lambda i: p_values[i])
    adjusted = [0.0] * m
    running = 1.0
    for rank in range(m - 1, -1, -1):
        i = order[rank]
        running = min(running, p_values[i] * m / (rank + 1))
        adjusted[i] = min(1.0, running)
    return adjusted


class Family:
    """One set of variables, asked about any number of targets."""

    def __init__(self, columns: dict[str, list[float]]) -> None:
        self.names = sorted(columns)
        self.vectors = {n: centred(columns[n]) for n in self.names}
        self.size = len(columns[self.names[0]])

    def _rho(self, name: str, target: tuple[list[float], float]) -> float:
        fx, fnorm = self.vectors[name]
        fy, ynorm = target
        if fnorm <= 0 or ynorm <= 0:
            return 0.0
        return sum(map(mul, fx, fy)) / (fnorm * ynorm)

    def against(
        self,
        target_values: list[float],
        *,
        seed: int = 20260927,
        permutations: int = PERMUTATIONS,
        rho_floor: float = 0.05,
    ) -> dict[str, object]:
        target = centred(target_values)
        observed = {n: self._rho(n, target) for n in self.names}
        observed_max = max(abs(v) for v in observed.values())

        rng = random.Random(seed)
        beats = dict.fromkeys(self.names, 0)
        family_beats = 0
        pool = list(target[0])
        for _ in range(permutations):
            rng.shuffle(pool)
            shuffled = (pool, target[1])
            best = 0.0
            for n in self.names:
                r = abs(self._rho(n, shuffled))
                if r >= abs(observed[n]):
                    beats[n] += 1
                if r > best:
                    best = r
            if best >= observed_max:
                family_beats += 1

        raw = [(beats[n] + 1) / (permutations + 1) for n in self.names]
        bh = benjamini_hochberg(raw)
        m = len(self.names)
        return {
            "variables": m,
            "observations": self.size,
            "permutations": permutations,
            "largest_abs_rho": round(observed_max, 4),
            "p_family": (family_beats + 1) / (permutations + 1),
            "per_variable": {
                n: {
                    "rho": round(observed[n], 4),
                    "p_raw": round(raw[k], 5),
                    "p_bonferroni": round(min(1.0, raw[k] * m), 5),
                    "p_bh": round(bh[k], 5),
                    "survives": min(1.0, raw[k] * m) < 0.05
                    and abs(observed[n]) >= rho_floor,
                }
                for k, n in enumerate(self.names)
            },
        }


def survivors(block: dict[str, object]) -> list[tuple[str, float, float]]:
    per = block["per_variable"]  # type: ignore[index]
    rows = [
        (n, v["rho"], v["p_bonferroni"])  # type: ignore[index]
        for n, v in per.items()  # type: ignore[union-attr]
        if v["survives"]  # type: ignore[index]
    ]
    return sorted(rows, key=lambda r: -abs(r[1]))


def boot_ci(
    values: list[float], *, seed: int = 20260927, draws: int = 8000
) -> tuple[float, float]:
    n = len(values)
    if n < 2:
        return float("nan"), float("nan")
    rng = random.Random(seed)
    pick = rng.choices
    means = sorted(sum(pick(values, k=n)) / n for _ in range(draws))
    return means[int(0.025 * draws)], means[int(0.975 * draws)]
