"""Regime-analysis monitoring queries and the one direct lifecycle
operation this milestone exposes beyond `run_regime_analysis` (`docs/61`
§5.3/§8, ADR-0045). The instruction names no explicit archive operation
either -- `archive_regime_analysis` is an ADR-added universal escape
hatch, mirroring `analytics.correlation.archive_correlation_analysis`/
`analytics.cointegration.archive_cointegration_analysis`/
`analytics.lead_lag.archive_lead_lag_analysis`.
"""

from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.analytics.regime import events, repository
from aurum_core.analytics.regime.lifecycle import (
    assert_legal_regime_analysis_transition,
)


def archive_regime_analysis(
    *, regime_analysis_id: str, at: datetime, reason: str
) -> repository.RegimeAnalysis:
    """`docs/61` §5.3: any non-terminal status -> `archived`. Legal from
    every non-terminal status via this one operation -- mirrors every
    prior module's universal-terminal precedent."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    current = repository.assemble_regime_analysis(regime_analysis_id)
    assert_legal_regime_analysis_transition(current.status, "archived")
    events.record_event(
        regime_analysis_id=regime_analysis_id,
        kind="REGIME_ANALYSIS_ARCHIVED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_regime_analysis(regime_analysis_id)


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeStreak:
    regime_classification: str
    run_count: int
    started_at: datetime
    ended_at: datetime


def compute_longest_regime_duration(regime_analysis_id: str) -> RegimeStreak | None:
    """`docs/61` §8: the longest consecutive same-classification streak
    across a `RegimeAnalysis`'s own full history -- `None` when no
    results have been recorded yet. Ties (two streaks of equal length)
    resolve to the *earliest* such streak found, a deterministic,
    disclosed convention."""
    results = repository.list_historical_regime_results(regime_analysis_id)
    if not results:
        return None

    best: RegimeStreak | None = None
    streak_classification = results[0].regime_classification
    streak_start = results[0].created_at
    streak_end = results[0].created_at
    streak_count = 1

    def _flush(classification: str, count: int, start: datetime, end: datetime) -> None:
        nonlocal best
        if best is None or count > best.run_count:
            best = RegimeStreak(
                regime_classification=classification,
                run_count=count,
                started_at=start,
                ended_at=end,
            )

    for result in results[1:]:
        if result.regime_classification == streak_classification:
            streak_count += 1
            streak_end = result.created_at
        else:
            _flush(streak_classification, streak_count, streak_start, streak_end)
            streak_classification = result.regime_classification
            streak_start = result.created_at
            streak_end = result.created_at
            streak_count = 1
    _flush(streak_classification, streak_count, streak_start, streak_end)
    return best


def compute_most_frequent_regime(regime_analysis_id: str) -> str | None:
    """`docs/61` §8: the mode of all historical classifications --
    `None` when no results have been recorded yet. Ties broken by the
    alphabetically-lowest classification label, a deterministic,
    disclosed convention (never relying on `Counter`'s own insertion-
    order tie-break)."""
    results = repository.list_historical_regime_results(regime_analysis_id)
    if not results:
        return None
    counts = Counter(r.regime_classification for r in results)
    ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ordered[0][0]


def compute_transition_frequency(regime_analysis_id: str) -> Decimal | None:
    """`docs/61` §8: the fraction of `RegimeHistory` rows where the
    classification actually changed -- `None` when no re-runs have
    happened yet (a first run alone has no history row to measure)."""
    history = repository.list_regime_history(regime_analysis_id)
    if not history:
        return None
    changed = sum(
        1
        for h in history
        if h.previous_regime_classification != h.new_regime_classification
    )
    return Decimal(changed) / Decimal(len(history))
