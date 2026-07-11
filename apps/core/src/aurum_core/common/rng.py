"""Seeded randomness (docs/02 P-01: "All randomness is seeded and the
seed recorded"). `SeededRng` is the only randomness source any
deterministic-plane code may use — never the bare `random` module,
`secrets`, or a wall-clock-derived seed. No strategy, regime, or risk
code uses randomness at all today (rule-based, closed-form); the actual
consumer this milestone introduces is `research.robustness` (parameter
perturbation, Monte Carlo trade-order reshuffling, bootstrap resampling
— task scope item 9: "seeded randomness only, with the seed persisted").

Wraps `random.Random` (Mersenne Twister): given the same integer seed,
every method call sequence below produces bit-identical output on any
platform running the same CPython version — this is a documented
property of the algorithm, not an assumption unique to this wrapper.
"""

from collections.abc import Sequence
from random import Random
from typing import TypeVar

_T = TypeVar("_T")


class SeededRng:
    """`seed` is always available on the instance so callers can persist
    it alongside whatever they generated (experiment records, §ADR-0004
    style fingerprint fields) — reproducing a run means reconstructing
    this exact object from that one integer, nothing else."""

    def __init__(self, *, seed: int) -> None:
        self._seed = seed
        self._random = Random(seed)

    @property
    def seed(self) -> int:
        return self._seed

    def random(self) -> float:
        """Uniform float in `[0.0, 1.0)` — the one primitive every other
        method here is built from."""
        return self._random.random()

    def randint(self, low: int, high: int) -> int:
        """Uniform integer in `[low, high]` (inclusive both ends, matching
        `random.Random.randint`'s own convention)."""
        return self._random.randint(low, high)

    def shuffled(self, sequence: Sequence[_T]) -> list[_T]:
        """A **new** shuffled list — never mutates `sequence` in place,
        so the caller's original (e.g. chronological trade) order stays
        available for comparison, which Monte Carlo trade-order
        reshuffling (task scope item 9) needs."""
        items = list(sequence)
        self._random.shuffle(items)
        return items

    def sample(self, population: Sequence[_T], count: int) -> list[_T]:
        """`count` distinct elements, without replacement — for
        parameter-space or trial subsampling."""
        return self._random.sample(list(population), count)

    def choices_with_replacement(
        self, population: Sequence[_T], count: int
    ) -> list[_T]:
        """`count` elements drawn **with** replacement — the bootstrap
        resampling primitive (task scope item 9: "bootstrap confidence
        intervals"), deliberately distinct from `sample` (without
        replacement) since the two are not interchangeable for that
        purpose."""
        if len(population) == 0:
            raise ValueError("population must be non-empty")
        return [
            population[self._random.randrange(len(population))] for _ in range(count)
        ]
