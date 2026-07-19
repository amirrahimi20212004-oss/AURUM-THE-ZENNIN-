"""Lead/lag-analysis monitoring queries and the one direct lifecycle
operation this milestone exposes beyond `run_lead_lag_analysis`
(`docs/60` §5.3/§8, ADR-0044). The instruction names no explicit
archive operation either -- `archive_lead_lag_analysis` is an
ADR-added universal escape hatch, mirroring `analytics.correlation
.archive_correlation_analysis`/`analytics.cointegration
.archive_cointegration_analysis`.
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.analytics.lead_lag import events, repository
from aurum_core.analytics.lead_lag.lifecycle import (
    assert_legal_lead_lag_analysis_transition,
)
from aurum_core.analytics.lead_lag.statistics import mean


def archive_lead_lag_analysis(
    *, lead_lag_analysis_id: str, at: datetime, reason: str
) -> repository.LeadLagAnalysis:
    """`docs/60` §5.3: any non-terminal status -> `archived`. Legal from
    every non-terminal status via this one operation -- mirrors every
    prior module's universal-terminal precedent."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    current = repository.assemble_lead_lag_analysis(lead_lag_analysis_id)
    assert_legal_lead_lag_analysis_transition(current.status, "archived")
    events.record_event(
        lead_lag_analysis_id=lead_lag_analysis_id,
        kind="LEAD_LAG_ANALYSIS_ARCHIVED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_lead_lag_analysis(lead_lag_analysis_id)


def compute_lead_lag_stability(lead_lag_analysis_id: str) -> Decimal | None:
    """`docs/60` §8: `1 / (1 + stdev(correlation_at_best_lag history))`
    -- mirrors `analytics.correlation.compute_correlation_stability`'s
    identical transform (bounded in `(0, 1]`, higher means more
    stable). `None` with fewer than two recorded results, since a
    stdev needs at least two points."""
    results = repository.list_historical_lead_lag_results(lead_lag_analysis_id)
    if len(results) < 2:
        return None
    coefficients = [r.correlation_at_best_lag for r in results]
    coefficient_mean = mean(coefficients)
    variance = sum(
        ((c - coefficient_mean) ** 2 for c in coefficients), Decimal(0)
    ) / Decimal(len(coefficients) - 1)
    stdev = variance.sqrt()
    return Decimal(1) / (Decimal(1) + stdev)


def compute_lag_evolution(
    lead_lag_analysis_id: str,
) -> tuple[tuple[int, datetime], ...]:
    """`docs/60` §8: every recorded best lag for this `LeadLagAnalysis`,
    paired with when it was recorded, in chronological order -- mirrors
    `analytics.correlation.compute_coefficient_evolution` applied to
    the lag itself rather than a coefficient."""
    results = repository.list_historical_lead_lag_results(lead_lag_analysis_id)
    return tuple((r.best_lag, r.created_at) for r in results)
