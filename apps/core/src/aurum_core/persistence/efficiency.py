"""Phase 7 — an ordinal efficiency score, and why it is only ordinal.

The brief asks for a score combining reaction speed, absorption speed and
persistence duration, and says it is descriptive. Taking that seriously
rules out the obvious implementation: a weighted sum of three quantities
measured in different units needs weights, weights are free parameters, and
a free parameter in a descriptive statistic is the thing this programme has
spent five milestones removing.

So the score is the **average of ranks**. It orders cells and says nothing
about the distance between them, which is exactly as much as three
incommensurable measurements support. Its three components travel with it
on every record, because a composite that has shed its inputs is the
easiest number here to over-read.

**Lower is faster.** A cell that peaks early, absorbs early and has a short
half-life gets a low mean rank. That is "efficient" in the sense the brief
means — the market finished pricing the information quickly — and it is
emphatically **not** a quality judgement, a ranking of markets, or an input
to anything that trades. A market that absorbs information instantly is one
where the information was never actionable.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from aurum_core.persistence.models import EfficiencyScore, PersistenceError


@dataclass(frozen=True, slots=True)
class EfficiencyInput:
    """One cell's three measured components."""

    cell: str
    asset_class: str
    peak_horizon_minutes: int
    absorption_minutes: int | None
    half_life_minutes: Decimal | None


def _ranks(values: Sequence[Decimal]) -> list[int]:
    """Dense ranks, ties sharing the lower rank. 1 is smallest/fastest."""
    ordered = sorted(range(len(values)), key=lambda i: values[i])
    out = [0] * len(values)
    rank = 0
    for position, index in enumerate(ordered):
        if position == 0 or values[index] != values[ordered[position - 1]]:
            rank = position + 1
        out[index] = rank
    return out


def score_efficiency(inputs: Sequence[EfficiencyInput]) -> list[EfficiencyScore]:
    """Rank cells on each component, then average the ranks.

    A `None` absorption or half-life means the response was still elevated
    at the longest horizon measured. That is the *slowest* observed
    behaviour, not missing data, so it ranks last rather than being dropped
    — dropping it would remove exactly the cells the score is meant to
    identify.
    """
    if len(inputs) < 2:
        raise PersistenceError(
            "an efficiency ranking needs at least two cells; ranking one cell "
            "restates its own input"
        )

    longest_absorption = Decimal(max((i.absorption_minutes or 0) for i in inputs) + 1)
    longest_half_life = max(
        (i.half_life_minutes or Decimal(0)) for i in inputs
    ) + Decimal(1)

    peaks = [Decimal(i.peak_horizon_minutes) for i in inputs]
    absorptions = [
        (
            Decimal(i.absorption_minutes)
            if i.absorption_minutes is not None
            else longest_absorption
        )
        for i in inputs
    ]
    half_lives = [
        i.half_life_minutes if i.half_life_minutes is not None else longest_half_life
        for i in inputs
    ]

    rank_peak = _ranks(peaks)
    rank_absorption = _ranks(absorptions)
    rank_half_life = _ranks(half_lives)

    out: list[EfficiencyScore] = []
    for index, item in enumerate(inputs):
        mean_rank = Decimal(
            rank_peak[index] + rank_absorption[index] + rank_half_life[index]
        ) / Decimal(3)
        out.append(
            EfficiencyScore(
                cell=item.cell,
                asset_class=item.asset_class,
                peak_horizon_minutes=item.peak_horizon_minutes,
                absorption_minutes=item.absorption_minutes,
                half_life_minutes=item.half_life_minutes,
                rank_peak=rank_peak[index],
                rank_absorption=rank_absorption[index],
                rank_half_life=rank_half_life[index],
                mean_rank=mean_rank,
                cells_ranked=len(inputs),
            )
        )
    return sorted(out, key=lambda s: (s.mean_rank, s.cell))
