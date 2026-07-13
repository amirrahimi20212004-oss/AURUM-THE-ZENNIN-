"""Historical Comparison (`docs/19` §6; ADR-0013 Part F). Reuses
`research.similarity.find_similar_samples`/`SimilarityResult` directly
— Milestone 5 infrastructure already forbidden from producing a
probability or edge claim by its own design. Persists the result
(counts, distances, references only) as a `shadow_events` row
(`kind="historical_comparison"`) — never a new similarity algorithm,
never a probability, only references.
"""

from collections.abc import Sequence
from datetime import datetime

from aurum_core.common.time import require_utc
from aurum_core.research.similarity import (
    HistoricalSample,
    SimilarityQuery,
    SimilarityResult,
    find_similar_samples,
)
from aurum_core.shadow.events import record_shadow_event


def record_historical_comparison(
    *,
    session_id: str,
    correlation_id: str,
    query: SimilarityQuery,
    pool: Sequence[HistoricalSample],
    at: datetime,
    max_matches: int = 20,
) -> SimilarityResult:
    """`docs/19` §6: "store nearest historical trades, similarity
    references, regime, strategy, validation outcome. Never calculate
    probabilities. Only references." `result.matches` carries exactly
    `sample_id`/`feature_distance`/`dataset_reference`/`snapshot_reference`
    per match — nothing resembling a win rate or expected value."""
    require_utc(at, field_name="at")
    result = find_similar_samples(query=query, pool=pool, max_matches=max_matches)
    record_shadow_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="historical_comparison",
        payload={
            "strategy_id": result.strategy_id,
            "regime": result.regime,
            "session": result.session,
            "volatility_class": result.volatility_class,
            "historical_sample_count": result.historical_sample_count,
            "basis": result.basis,
            "matches": [
                {
                    "sample_id": match.sample_id,
                    "feature_distance": str(match.feature_distance),
                    "dataset_reference": match.dataset_reference,
                    "snapshot_reference": match.snapshot_reference,
                }
                for match in result.matches
            ],
            "dataset_references": list(result.dataset_references),
            "snapshot_references": list(result.snapshot_references),
        },
        recorded_at=at,
    )
    return result
