"""What Aurum's own research has cost, and what it bought.

Every other module here prices an external instrument. This one prices
Aurum, and it is the only measurement in P400 whose data this repository
already owns in full: nine milestones of evidence documents, each recording
what it set out to test, what it concluded, and what it changed.

**The ranking this produces is uncomfortable and that is the point.** The
activities that score highest are not the ones that took the most work.
Falsifying an assumption costs days and changes the roadmap; running
another study against the same data costs weeks and changes nothing,
because the answer keeps coming back the same. Aurum has done a great deal
of the second.

`ResearchActivity.information_gain` is a crude index and is documented as
such on the record. The ordering it produces is robust to the weights - the
gap between the best and worst activities is an order of magnitude, not a
few percent - so the conclusion does not rest on the arbitrary part.
"""

from __future__ import annotations

from decimal import Decimal

from aurum_core.geometry.models import GeometryError, ResearchActivity


def rank_by_efficiency(activities: list[ResearchActivity]) -> list[ResearchActivity]:
    """Sort activities by information gain per day, most efficient first."""
    if not activities:
        raise GeometryError("nothing to rank")
    return sorted(activities, key=lambda a: a.research_efficiency, reverse=True)


def portfolio_efficiency(activities: list[ResearchActivity]) -> Decimal:
    """Total gain over total cost - what the whole programme returned per day.

    Reported alongside the per-activity ranking because the two answer
    different questions. The ranking says what to do more of; this says
    whether the programme as a whole has been worth its calendar.
    """
    if not activities:
        raise GeometryError("nothing to measure")
    gain = sum((a.information_gain for a in activities), Decimal(0))
    cost = sum((a.cost_days for a in activities), Decimal(0))
    if cost <= 0:
        raise GeometryError("total cost must be positive")
    return gain / cost


def wasted_fraction(activities: list[ResearchActivity]) -> Decimal:
    """Share of calendar spent on activities that changed no decision.

    The sharpest single number available about a research programme, and
    the one most likely to be left uncomputed.
    """
    total = sum((a.cost_days for a in activities), Decimal(0))
    if total <= 0:
        raise GeometryError("total cost must be positive")
    idle = sum(
        (
            a.cost_days
            for a in activities
            if a.decisions_changed == 0 and a.assumptions_falsified == 0
        ),
        Decimal(0),
    )
    return idle / total
