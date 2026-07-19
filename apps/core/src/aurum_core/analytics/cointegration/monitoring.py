"""Cointegration-analysis monitoring queries and the one direct
lifecycle operation this milestone exposes beyond
`run_cointegration_analysis` (`docs/59` §5.3/§8, ADR-0043). The
instruction names no explicit archive operation either --
`archive_cointegration_analysis` is an ADR-added universal escape hatch,
mirroring `analytics.correlation.archive_correlation_analysis`.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.analytics.cointegration import events, repository
from aurum_core.analytics.cointegration.lifecycle import (
    assert_legal_cointegration_analysis_transition,
)
from aurum_core.analytics.cointegration.statistics import mean


def archive_cointegration_analysis(
    *, cointegration_analysis_id: str, at: datetime, reason: str
) -> repository.CointegrationAnalysis:
    """`docs/59` §5.3: any non-terminal status -> `archived`. Legal from
    every non-terminal status via this one operation -- mirrors every
    prior module's universal-terminal precedent."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    current = repository.assemble_cointegration_analysis(cointegration_analysis_id)
    assert_legal_cointegration_analysis_transition(current.status, "archived")
    events.record_event(
        cointegration_analysis_id=cointegration_analysis_id,
        kind="COINTEGRATION_ANALYSIS_ARCHIVED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_cointegration_analysis(cointegration_analysis_id)


def compute_cointegration_stability(
    cointegration_analysis_id: str,
) -> Decimal | None:
    """`docs/59` §8: `1 / (1 + stdev(test_statistic history))` -- mirrors
    `analytics.correlation.compute_correlation_stability`'s identical
    transform (bounded in `(0, 1]`, higher means more stable). `None`
    with fewer than two recorded results, since a stdev needs at least
    two points."""
    results = repository.list_historical_cointegration_results(
        cointegration_analysis_id
    )
    if len(results) < 2:
        return None
    statistics = [r.test_statistic for r in results]
    statistic_mean = mean(statistics)
    variance = sum(
        ((s - statistic_mean) ** 2 for s in statistics), Decimal(0)
    ) / Decimal(len(statistics) - 1)
    stdev = variance.sqrt()
    return Decimal(1) / (Decimal(1) + stdev)


def compute_result_evolution(
    cointegration_analysis_id: str,
) -> tuple[tuple[Decimal, datetime], ...]:
    """`docs/59` §8: every recorded test statistic for this
    `CointegrationAnalysis`, paired with when it was recorded, in
    chronological order -- mirrors
    `analytics.correlation.compute_coefficient_evolution`."""
    results = repository.list_historical_cointegration_results(
        cointegration_analysis_id
    )
    return tuple((r.test_statistic, r.created_at) for r in results)


@dataclass(frozen=True, slots=True, kw_only=True)
class CointegrationPersistence:
    total_count: int
    detected_count: int
    fraction: Decimal | None


def compute_cointegration_persistence(
    cointegration_analysis_id: str,
) -> CointegrationPersistence:
    """`docs/59` §8: fraction/count of this `CointegrationAnalysis`'s own
    historical results with `cointegration_detected=True` -- a genuinely
    new metric this milestone, with no Milestone 40 equivalent (ADR-0043
    Context). `fraction` is `None` when no results have been recorded
    yet."""
    results = repository.list_historical_cointegration_results(
        cointegration_analysis_id
    )
    total_count = len(results)
    detected_count = sum(1 for r in results if r.cointegration_detected)
    fraction = (
        Decimal(detected_count) / Decimal(total_count) if total_count > 0 else None
    )
    return CointegrationPersistence(
        total_count=total_count, detected_count=detected_count, fraction=fraction
    )
