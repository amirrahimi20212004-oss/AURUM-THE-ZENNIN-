"""Correlation-analysis monitoring queries and the one direct lifecycle
operation this milestone exposes beyond `run_correlation` (`docs/58`
§5.3/§8, ADR-0042). The instruction names no explicit archive operation
either -- `archive_correlation_analysis` is an ADR-added universal
escape hatch, mirroring every other entity in this arc.
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.analytics.correlation import events, repository
from aurum_core.analytics.correlation.lifecycle import (
    assert_legal_correlation_analysis_transition,
)
from aurum_core.analytics.correlation.statistics import mean


def archive_correlation_analysis(
    *, correlation_analysis_id: str, at: datetime, reason: str
) -> repository.CorrelationAnalysis:
    """`docs/58` §5.3: any non-terminal status -> `archived`. Legal from
    every non-terminal status via this one operation -- mirrors every
    prior module's universal-terminal precedent."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    current = repository.assemble_correlation_analysis(correlation_analysis_id)
    assert_legal_correlation_analysis_transition(current.status, "archived")
    events.record_event(
        correlation_analysis_id=correlation_analysis_id,
        kind="CORRELATION_ANALYSIS_ARCHIVED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_correlation_analysis(correlation_analysis_id)


def compute_correlation_stability(correlation_analysis_id: str) -> Decimal | None:
    """`docs/58` §8: `1 / (1 + stdev(coefficient history))` -- mirrors
    `relationship_discovery.scoring.compute_stability_score`'s identical
    transform (bounded in `(0, 1]`, higher means more stable). `None`
    with fewer than two recorded results, since a stdev needs at least
    two points."""
    results = repository.list_historical_correlation_results(correlation_analysis_id)
    if len(results) < 2:
        return None
    coefficients = [r.correlation_coefficient for r in results]
    coefficient_mean = mean(coefficients)
    variance = sum(
        ((c - coefficient_mean) ** 2 for c in coefficients), Decimal(0)
    ) / Decimal(len(coefficients) - 1)
    stdev = variance.sqrt()
    return Decimal(1) / (Decimal(1) + stdev)


def compute_coefficient_evolution(
    correlation_analysis_id: str,
) -> tuple[tuple[Decimal, datetime], ...]:
    """`docs/58` §8: every recorded coefficient for this
    `CorrelationAnalysis`, paired with when it was recorded, in
    chronological order."""
    results = repository.list_historical_correlation_results(correlation_analysis_id)
    return tuple((r.correlation_coefficient, r.created_at) for r in results)
