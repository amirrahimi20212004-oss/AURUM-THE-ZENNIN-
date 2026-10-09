"""Phases 3 and 6 — relationships measured across cells rather than within one.

**This module carries the milestone's confirmatory budget, and the reason is
arithmetic.** M108 measured the control-day supply behind every reaction: 66
release-free days for EUR/USD, USD/JPY and gold, 180 for bitcoin. A
day-shift null's smallest expressible p is `1/(controls+1)`, so 66 controls
floor it at 0.0149 and a Bonferroni family of more than three tests is
unreachable before anything is measured. Splitting a sample by regime splits
its control days with it — ~33 each, floor 0.0294, a family of exactly one.

So the per-cell phases cannot carry a confirmatory claim here, and saying
so is not pessimism: it is the difference between a negative result and an
uninformative one. What *can* carry a claim is a question whose sample size
is **the number of cells**. "Do higher-volatility periods absorb
information faster?" is such a question: each cell contributes one
(volatility, half-life) pair, and forty cells give forty observations
regardless of how few control days any one of them had.

**The permutation is stratified by instrument, and that is the whole
design.** Cells from one instrument share its microstructure, its trading
hours and its typical volatility, so a naive shuffle across all cells would
test "do instruments with higher volatility have shorter half-lives" —
a between-instrument comparison with an effective n of four, dressed up as
forty. Permuting the pairing *within* each instrument destroys only the
link under test and holds instrument identity fixed, which asks the
question actually being asked: within a given market, do its
higher-volatility periods absorb faster?

**Spearman, not Pearson.** Half-lives are bounded below by zero, heavily
skewed, and read off interpolations; realised volatilities are skewed too.
A rank correlation asks whether the ordering holds, which is all that three
significant figures of a half-life can support.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from aurum_core.persistence.models import PersistenceError

MIN_CELLS = 12
"""[RESEARCH DEFAULT — UNVALIDATED] Below this a rank correlation is
dominated by which handful of cells happened to be measurable. Disclosed as
a round number, and reported alongside every result so a reader can see how
close to it the study ran."""

DEFAULT_PERMUTATIONS = 2000
"""Floors the empirical p at 1/2001 = 0.0005. Permutations are cheap here —
the unit is a cell, not a bar — so the floor is set far below any family
threshold this study will use, which is the one place in the programme
where power is not the binding constraint."""


@dataclass(frozen=True, slots=True)
class Association:
    """A rank relationship measured across cells, against its own null."""

    name: str
    hypothesis: str
    n_cells: int
    groups: int
    spearman: Decimal
    null_median: Decimal
    empirical_p: Decimal
    permutations: int
    p_floor: Decimal
    direction_expected: str
    direction_observed: str
    consistent_with_hypothesis: bool
    notes: str = ""


def _average_ranks(values: Sequence[Decimal]) -> list[Decimal]:
    """Ranks with ties averaged, so tied cells cannot be ordered by accident."""
    indexed = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [Decimal(0)] * len(values)
    position = 0
    while position < len(indexed):
        end = position
        while (
            end + 1 < len(indexed)
            and values[indexed[end + 1]] == values[indexed[position]]
        ):
            end += 1
        shared = Decimal(position + end + 2) / Decimal(2)
        for k in range(position, end + 1):
            ranks[indexed[k]] = shared
        position = end + 1
    return ranks


def spearman(xs: Sequence[Decimal], ys: Sequence[Decimal]) -> Decimal:
    """Rank correlation. Returns 0 when either series is constant."""
    if len(xs) != len(ys):
        raise PersistenceError(
            f"series lengths differ ({len(xs)} vs {len(ys)}); a misaligned "
            "pair measures the association of unrelated cells"
        )
    if len(xs) < 3:
        raise PersistenceError("a rank correlation needs at least three cells")
    rx, ry = _average_ranks(xs), _average_ranks(ys)
    n = Decimal(len(rx))
    mx, my = sum(rx, Decimal(0)) / n, sum(ry, Decimal(0)) / n
    cov = sum(((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True)), Decimal(0))
    vx = sum(((a - mx) ** 2 for a in rx), Decimal(0))
    vy = sum(((b - my) ** 2 for b in ry), Decimal(0))
    if vx <= 0 or vy <= 0:
        return Decimal(0)
    return cov / (vx.sqrt() * vy.sqrt())


def _group_positions(groups: Sequence[str]) -> dict[str, list[int]]:
    positions: dict[str, list[int]] = {}
    for index, group in enumerate(groups):
        positions.setdefault(group, []).append(index)
    return positions


def _rotate_within_groups(
    ys: Sequence[Decimal],
    positions: Mapping[str, list[int]],
    step: int,
) -> list[Decimal]:
    """Rotate `ys` inside each group, **with a different offset per group**.

    The offsets are the mixed-radix digits of `step`, so consecutive steps
    enumerate distinct combinations rather than repeating a handful.

    **The first draft used one shared offset for every group and it was
    wrong.** Four groups of five cells then had only four distinct null
    configurations, repeated for however many permutations were requested.
    When none of those four beat the observation the empirical p came back
    as `1/(permutations+1)` — 0.0020 at 500 permutations — which reads as
    overwhelming evidence and is really "none of my four attempts won". On a
    deterministic noise fixture that produced a p of 0.0020 for a rank
    correlation of 0.245.

    A rotation rather than a shuffle, for the reason the rest of the
    platform rotates: it is deterministic, so a replay reproduces the null
    exactly and there is no seed to disclose.
    """
    out = list(ys)
    remainder = step
    for members in positions.values():
        size = len(members)
        if size < 2:
            continue
        offset = remainder % size
        remainder //= size
        if offset == 0:
            continue
        for slot, index in enumerate(members):
            out[index] = ys[members[(slot + offset) % size]]
    return out


def distinct_configurations(groups: Sequence[str]) -> int:
    """How many distinct within-group rotations exist, minus the identity.

    **This, not the number of permutations requested, caps the resolution of
    the null.** Asking for 2,000 permutations when only 624 arrangements
    exist does not buy a p-floor of 1/2001; it re-tests the same 624
    arrangements and reports a floor it cannot support.
    """
    total = 1
    for members in _group_positions(groups).values():
        total *= max(len(members), 1)
    return max(total - 1, 0)


def measure_association(
    xs: Sequence[Decimal],
    ys: Sequence[Decimal],
    groups: Sequence[str],
    *,
    name: str,
    hypothesis: str,
    direction_expected: str,
    permutations: int = DEFAULT_PERMUTATIONS,
) -> Association:
    """Spearman across cells, against a within-group rotation null.

    `groups` is the stratum each cell belongs to — the instrument, in
    practice. Cells inside a stratum are permuted against each other and
    never across strata, so the result is a within-instrument statement and
    cannot be inflated by the fact that different markets differ.

    `direction_expected` is `"negative"` or `"positive"` and must be stated
    **before** the result is read. The test is two-sided regardless; the
    declared direction only decides whether a significant result is recorded
    as consistent with the hypothesis or as contradicting it, which is a
    distinction a post-hoc reading always loses.
    """
    if direction_expected not in {"negative", "positive"}:
        raise PersistenceError(
            "direction_expected must be stated as 'negative' or 'positive' "
            "before the measurement; a hypothesis with no declared sign is "
            "confirmed by any outcome"
        )
    if not (len(xs) == len(ys) == len(groups)):
        raise PersistenceError("xs, ys and groups must be the same length")
    if len(xs) < MIN_CELLS:
        raise PersistenceError(
            f"{len(xs)} cells is below MIN_CELLS={MIN_CELLS}; a rank "
            "correlation on fewer is dominated by which cells happened to be "
            "measurable"
        )
    if permutations < 20:
        raise PersistenceError(
            "at least 20 permutations are needed for an empirical p below "
            "0.05 to be expressible at all"
        )

    sizes: dict[str, int] = {}
    for group in groups:
        sizes[group] = sizes.get(group, 0) + 1
    if max(sizes.values()) < 2:
        raise PersistenceError(
            "every stratum holds one cell, so a within-group permutation "
            "cannot move anything; this would report a null of zero variance "
            "and a p of 1/(permutations+1) for any input"
        )

    observed = spearman(xs, ys)
    positions = _group_positions(groups)
    available = distinct_configurations(groups)
    used = min(permutations, available)
    if used < 20:
        raise PersistenceError(
            f"only {available} distinct within-group arrangements exist for "
            f"these strata; a null of that size cannot express a p below "
            f"{Decimal(1) / Decimal(available + 1)}, so no result here could "
            "be read as significant however large the correlation"
        )
    null: list[Decimal] = []
    for step in range(1, used + 1):
        rotated = _rotate_within_groups(ys, positions, step)
        null.append(spearman(xs, rotated))
    ordered = sorted(null)
    at_least = sum(1 for value in null if abs(value) >= abs(observed))
    empirical_p = Decimal(1 + at_least) / Decimal(1 + len(null))
    observed_direction = (
        "negative" if observed < 0 else ("positive" if observed > 0 else "none")
    )

    distinct = len({o.quantize(Decimal("0.000001")) for o in null})
    largest = max(sizes.values())
    notes = (
        f"{len(sizes)} strata, largest holds {largest} cells; "
        f"{available} distinct within-group arrangements exist and {used} "
        f"were used, producing {distinct} distinct null values"
    )
    if distinct < 20:
        notes += (
            " — too few to resolve a p below 0.05, so this result is "
            "descriptive regardless of the number printed"
        )

    return Association(
        name=name,
        hypothesis=hypothesis,
        n_cells=len(xs),
        groups=len(sizes),
        spearman=observed,
        null_median=ordered[len(ordered) // 2],
        empirical_p=empirical_p,
        permutations=len(null),
        p_floor=Decimal(1) / Decimal(1 + len(null)),
        direction_expected=direction_expected,
        direction_observed=observed_direction,
        consistent_with_hypothesis=observed_direction == direction_expected,
        notes=notes,
    )


@dataclass(frozen=True, slots=True)
class TransitionEvidence:
    """Phase 6 — whether a cell's persistence state predicts its next one."""

    transitions: int
    persisted_same: int
    accuracy: Decimal
    base_rate: Decimal
    """The accuracy of always guessing the single most common next state.
    **This, not 0.5, is what "predictive" has to beat.** A state that occurs
    in four of five periods is 80% predictable by a constant guess, and a
    model reporting 80% has learned nothing."""

    lift: Decimal
    empirical_p: Decimal
    permutations: int
    notes: str = ""


def measure_transitions(
    sequences: Sequence[Sequence[str]],
    *,
    permutations: int = DEFAULT_PERMUTATIONS,
) -> TransitionEvidence:
    """Does this period's persistence state predict the next period's?

    `sequences` is one ordered list of states per cell. The test is whether
    "next state equals current state" beats **the base rate of the most
    common state**, not whether it beats chance — a cell that is ABSORBED
    every period is trivially predictable and must not read as a finding.

    The null rotates each cell's own state sequence, which preserves how
    often each state occurs and destroys only the ordering.
    """
    pairs: list[tuple[str, str]] = []
    for sequence in sequences:
        for index in range(len(sequence) - 1):
            pairs.append((sequence[index], sequence[index + 1]))
    if len(pairs) < 8:
        raise PersistenceError(
            f"{len(pairs)} state transitions is too few to test; four cells "
            "over four periods give twelve, which is already thin"
        )

    counts: dict[str, int] = {}
    for _current, nxt in pairs:
        counts[nxt] = counts.get(nxt, 0) + 1
    base_rate = Decimal(max(counts.values())) / Decimal(len(pairs))
    same = sum(1 for current, nxt in pairs if current == nxt)
    accuracy = Decimal(same) / Decimal(len(pairs))

    null: list[Decimal] = []
    for step in range(permutations):
        rotated_pairs: list[tuple[str, str]] = []
        for sequence in sequences:
            if len(sequence) < 2:
                continue
            offset = 1 + (step % max(len(sequence) - 1, 1))
            rotated = [
                sequence[(i + offset) % len(sequence)] for i in range(len(sequence))
            ]
            for index in range(len(sequence) - 1):
                rotated_pairs.append((sequence[index], rotated[index + 1]))
        if not rotated_pairs:
            continue
        hits = sum(1 for current, nxt in rotated_pairs if current == nxt)
        null.append(Decimal(hits) / Decimal(len(rotated_pairs)))
    if not null:
        raise PersistenceError("transition null is empty")

    at_least = sum(1 for value in null if value >= accuracy)
    return TransitionEvidence(
        transitions=len(pairs),
        persisted_same=same,
        accuracy=accuracy,
        base_rate=base_rate,
        lift=accuracy - base_rate,
        empirical_p=Decimal(1 + at_least) / Decimal(1 + len(null)),
        permutations=len(null),
        notes=(
            f"{len(counts)} distinct next-states; the most common accounts "
            f"for {base_rate} of transitions, which is the bar"
        ),
    )
