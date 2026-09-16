"""Phase 4 — grouping events by strength, without grading them on their own exam.

The brief asks whether stronger events persist longer. The obvious
implementation ranks events by measured reaction strength, cuts them into
tiers, and then measures each tier's persistence — and it is circular. The
tier boundary is drawn *from* the reaction, so the top tier is the set of
events that reacted most in this sample, and part of what made them react
most is the noise in this sample. Measuring their persistence on the same
data then reports that noise back as a tier effect.

**So a tier is assigned on one window and tested on another.** `assign` sees
only the ranking window; `apply` labels events in the test window using the
*event names* the ranking produced, never their test-window strength. An
event class that appears only in the test window has no tier and is
excluded, which costs sample and is the price of the question being
answerable at all.

This is M105's lesson in a different costume. That milestone was caught
computing a family size from the subset that had already looked promising;
the same act here would be cutting tiers on the data that tests them.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from aurum_core.persistence.models import PersistenceError

Tier = Literal["A", "B", "C"]
TIERS: tuple[Tier, ...] = ("A", "B", "C")


@dataclass(frozen=True, slots=True)
class TierAssignment:
    """Which event class sits in which tier, and on what evidence."""

    tiers: Mapping[str, Tier]
    cuts: tuple[Decimal, Decimal]
    """The two tercile boundaries of the ranking window's strength
    distribution. Quantiles of the data, not levels anyone chose."""

    ranking_window: str
    ranked_classes: int
    strengths: Mapping[str, Decimal]

    def tier_of(self, event_class: str) -> Tier | None:
        return self.tiers.get(event_class)


def assign_tiers(
    strengths: Mapping[str, Decimal], *, ranking_window: str
) -> TierAssignment:
    """Cut event classes into terciles by measured strength.

    `strengths` must come from the **ranking window only**. Nothing in this
    function can check that — it is the caller's discipline, and the reason
    `ranking_window` is recorded on the result is so a reader can see which
    data drew the line.
    """
    if len(strengths) < len(TIERS):
        raise PersistenceError(
            f"{len(strengths)} event classes cannot fill {len(TIERS)} tiers; "
            "a tier holding one class is that class wearing a label"
        )
    ordered = sorted(strengths.items(), key=lambda kv: (-kv[1], kv[0]))
    values = sorted((v for _k, v in ordered), reverse=True)
    third = len(values) // 3
    cut_high = values[max(third - 1, 0)]
    cut_low = values[max(2 * third - 1, 0)]

    tiers: dict[str, Tier] = {}
    for name, value in ordered:
        if value >= cut_high:
            tiers[name] = "A"
        elif value >= cut_low:
            tiers[name] = "B"
        else:
            tiers[name] = "C"
    return TierAssignment(
        tiers=tiers,
        cuts=(cut_high, cut_low),
        ranking_window=ranking_window,
        ranked_classes=len(strengths),
        strengths=dict(strengths),
    )


def apply_tiers(
    assignment: TierAssignment, event_classes: Sequence[str]
) -> tuple[dict[Tier, list[int]], list[int]]:
    """Split test-window event indices by their ranking-window tier.

    Returns the per-tier index lists and the indices of events whose class
    the ranking window never saw. Those are **returned, not dropped
    silently**: an unassigned share large enough to matter changes what the
    tier comparison is a comparison of.
    """
    buckets: dict[Tier, list[int]] = {tier: [] for tier in TIERS}
    unassigned: list[int] = []
    for index, name in enumerate(event_classes):
        tier = assignment.tier_of(name)
        if tier is None:
            unassigned.append(index)
        else:
            buckets[tier].append(index)
    return buckets, unassigned
