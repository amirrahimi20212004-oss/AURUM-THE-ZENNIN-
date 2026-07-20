"""`evaluate_opportunity` (`docs/63` §5.3, ADR-0047) -- the sole scoring
write operation. Reads the referenced edge's own already-computed
`EdgeHealth`/`EdgeEvidence` facts directly from `edge_lifecycle` (a
deliberate departure from that module's own "caller-supplied, never
computed" convention -- this data already exists rather than being
newly derived here, ADR-0047 Context), computes the remaining
ranking-input components via this module's own independently-owned
saturating/compatibility formulas, and supersedes whichever other
opportunity was previously current for the same edge.
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.research import edge_lifecycle
from aurum_core.research.opportunity_ranking import events, repository
from aurum_core.research.opportunity_ranking.lifecycle import OpportunityRankingError
from aurum_core.research.opportunity_ranking.scoring import (
    OpportunityRankingParameters,
    compute_evidence_count_score,
    compute_historical_persistence_score,
    compute_overall_score,
    compute_regime_compatibility_score,
    compute_validation_frequency_score,
)


def evaluate_opportunity(
    *,
    opportunity_id: str,
    at: datetime,
    current_regime_classification: str | None = None,
    additional_components: dict[str, Decimal] | None = None,
    opportunity_score_id: str | None = None,
    params: OpportunityRankingParameters | None = None,
) -> repository.OpportunityScore:
    """`docs/63` §5.3. Raises `LookupError` if `opportunity_id`/its own
    edge does not exist, `OpportunityRankingError` if the opportunity is
    not `pending` or its edge is `retired`, `ValueError` if the edge has
    no recorded health yet, or if the final component key set does not
    exactly match `params.weights`' own key set."""
    current = repository.assemble_opportunity(opportunity_id)
    if current.status != "pending":
        raise OpportunityRankingError(
            f"evaluate_opportunity requires a 'pending' opportunity, got "
            f"{current.status!r}"
        )
    edge = edge_lifecycle.assemble_edge(current.edge_id)
    if edge.status == "retired":
        raise OpportunityRankingError(
            "evaluate_opportunity requires a non-retired edge, got 'retired'"
        )
    resolved_params = params or OpportunityRankingParameters()

    latest_health = edge_lifecycle.get_latest_edge_health(current.edge_id)
    if latest_health is None:
        raise ValueError(
            f"edge {current.edge_id!r} has no recorded EdgeHealth yet -- nothing "
            "to score"
        )
    evidence_count = len(edge_lifecycle.list_edge_evidence(current.edge_id))
    validation_frequency = edge_lifecycle.compute_validation_frequency(current.edge_id)

    base_components: dict[str, Decimal] = {
        "edge_health": latest_health.health_score,
        "statistical_confidence": latest_health.confidence,
        "relationship_stability": latest_health.stability,
        "evidence_count": compute_evidence_count_score(
            evidence_count=evidence_count, params=resolved_params
        ),
        "validation_frequency": compute_validation_frequency_score(
            validation_frequency=validation_frequency, params=resolved_params
        ),
        "historical_persistence": compute_historical_persistence_score(
            edge_created_at=edge.created_at, at=at, params=resolved_params
        ),
        "regime_compatibility": compute_regime_compatibility_score(
            edge_regime_context=current.regime_context,
            current_regime_classification=current_regime_classification,
        ),
    }

    resolved_additional = additional_components or {}
    overlap = set(resolved_additional) & set(base_components)
    if overlap:
        raise ValueError(
            f"additional_components must not collide with the standard ranking "
            f"inputs, got overlapping key(s): {sorted(overlap)}"
        )
    components = {**base_components, **resolved_additional}

    if set(components) != set(resolved_params.weights):
        raise ValueError(
            "components must exactly match the configured weight keys -- "
            f"components={sorted(components)}, weights={sorted(resolved_params.weights)}"
        )
    for name, value in components.items():
        if not (Decimal(0) <= value <= Decimal(1)):
            raise ValueError(
                f"component {name!r} must be between 0 and 1 inclusive, got {value}"
            )

    overall_score = compute_overall_score(
        components=components, weights=resolved_params.weights
    )

    resolved_opportunity_score_id = opportunity_score_id or new_id()
    repository.insert_opportunity_score(
        opportunity_score_id=resolved_opportunity_score_id,
        opportunity_id=opportunity_id,
        components=components,
        weights=resolved_params.weights,
        overall_score=overall_score,
        created_at=at,
    )
    events.record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityEvaluated",
        payload={
            "opportunity_score_id": resolved_opportunity_score_id,
            "overall_score": str(overall_score),
        },
        recorded_at=at,
    )

    prior_current = repository.get_current_opportunity_for_edge(
        edge_id=current.edge_id, exclude_opportunity_id=opportunity_id
    )
    if prior_current is not None:
        events.record_event(
            opportunity_id=prior_current.opportunity_id,
            kind="OpportunitySuperseded",
            payload={"superseded_by_opportunity_id": opportunity_id},
            recorded_at=at,
        )

    return repository.assemble_opportunity_score(resolved_opportunity_score_id)
