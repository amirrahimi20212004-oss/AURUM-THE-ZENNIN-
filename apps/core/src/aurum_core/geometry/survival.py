"""Ranking documented edges by how long they have survived, not how well.

**The rule P400 imposes is survival over performance, and it exists because
backtest performance is the one property a data-mined result always has.**
An effect that was documented in 1993 and still measurable in 2020 has
passed a test no in-sample Sharpe ratio can substitute for: it stayed alive
while everyone who read the paper traded against it.

So the ordering here is by years survived after publication, across how
many markets, at what evidence quality - and only then by anything
resembling return. A high-decay-risk effect with two post-publication years
ranks below a low-decay one with twenty, whatever their backtests say.

**Every record in this registry is external.** Aurum has not measured any
of these effects; it has measured its own, across six milestones, and found
nothing that survived. `EdgeRecord.aurum_can_test` marks the ones this
repository holds data capable of testing at all, which is the field that
converts a literature review into a work plan.
"""

from __future__ import annotations

from aurum_core.geometry.models import EdgeRecord, GeometryError

_QUALITY = {"MEASURED": 3, "VENDOR_PUBLISHED": 2, "ASSUMED": 1, "UNKNOWN": 0}
_DECAY = {"LOW": 3, "MEDIUM": 2, "HIGH": 1, "UNKNOWN": 0}


def _key(edge: EdgeRecord) -> tuple[int, int, int]:
    years = edge.years_post_publication.value or 0
    return (
        years,
        _QUALITY[edge.evidence_quality],
        _DECAY[edge.decay_risk],
    )


def rank_by_survival(edges: list[EdgeRecord]) -> list[EdgeRecord]:
    """Sort by post-publication survival, then evidence quality, then decay.

    Deliberately lexicographic rather than a weighted score. A weighted
    score would let a strong backtest offset weak survival evidence, which
    is precisely the substitution this module exists to refuse.
    """
    if not edges:
        raise GeometryError("nothing to rank")
    return sorted(edges, key=_key, reverse=True)


def testable_here(edges: list[EdgeRecord]) -> list[EdgeRecord]:
    """The subset this repository could actually test with data it holds.

    The gap between this list and the full registry is the honest scope of
    what Aurum can verify itself, as opposed to what it can only cite.
    """
    return [e for e in edges if e.aurum_can_test]
