"""Deterministic, `Decimal`-only health scoring and
`record_health_evaluation` (`docs/62` §5.4/§9, ADR-0046). No floats, no
seeded randomness, no Bayesian updating, no ML anywhere in this module.

`confidence`/`stability`/`regime_consistency` are caller-supplied at
evaluation time, never computed from evidence -- mirrors
`decision_engine.DecisionEvidence`'s own identical, disclosed precedent
(ADR-0046 Context). `validation_success`/`historical_persistence` are
internally derived from state this module already owns (accumulated
evidence count, edge age) and blended into `durability`, resolving the
numeric mismatch between the instruction's own five named health
inputs and four named persisted sub-scores.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.research.edge_lifecycle import events, repository
from aurum_core.research.edge_lifecycle.lifecycle import EdgeLifecycleError


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeLifecycleParameters:
    """Plain, hardcoded numerical parameters -- not routed through
    `aurum_core.registry`, mirroring `analytics.regime
    .RegimeParameters`'s identical precedent (ADR-0046 Decision)."""

    min_evidence_count: int = 2
    activation_threshold: Decimal = Decimal("0.6")
    weakening_threshold: Decimal = Decimal("0.4")
    weakening_persistence: int = 3
    retirement_threshold: Decimal = Decimal("0.2")
    evidence_reference_count: int = 5
    persistence_reference_days: Decimal = Decimal("90")
    confidence_weight: Decimal = Decimal("0.3")
    stability_weight: Decimal = Decimal("0.25")
    regime_consistency_weight: Decimal = Decimal("0.2")
    durability_weight: Decimal = Decimal("0.25")

    def __post_init__(self) -> None:
        if self.min_evidence_count < 1:
            raise ValueError("min_evidence_count must be a positive integer")
        if not (Decimal(0) < self.activation_threshold < Decimal(1)):
            raise ValueError("activation_threshold must be strictly between 0 and 1")
        if not (Decimal(0) < self.weakening_threshold < Decimal(1)):
            raise ValueError("weakening_threshold must be strictly between 0 and 1")
        if self.weakening_persistence < 1:
            raise ValueError("weakening_persistence must be a positive integer")
        if not (Decimal(0) < self.retirement_threshold < Decimal(1)):
            raise ValueError("retirement_threshold must be strictly between 0 and 1")
        if self.evidence_reference_count < 1:
            raise ValueError("evidence_reference_count must be a positive integer")
        if self.persistence_reference_days <= 0:
            raise ValueError("persistence_reference_days must be a positive Decimal")
        weights = (
            self.confidence_weight,
            self.stability_weight,
            self.regime_consistency_weight,
            self.durability_weight,
        )
        if any(weight < 0 for weight in weights):
            raise ValueError("weights must each be non-negative")
        total = sum(weights, Decimal(0))
        if total != Decimal(1):
            raise ValueError(
                "confidence_weight + stability_weight + regime_consistency_weight + "
                f"durability_weight must sum to exactly 1, got {total}"
            )


def compute_age_in_days(*, start: datetime, at: datetime) -> Decimal:
    """Exact `Decimal` elapsed-days computation from `timedelta`'s own
    integer `.days`/`.seconds`/`.microseconds` fields -- never via
    `.total_seconds()`, which returns a `float` (`docs/62` §9.2)."""
    delta = at - start
    total_seconds = (
        Decimal(delta.days) * Decimal(86400)
        + Decimal(delta.seconds)
        + Decimal(delta.microseconds) / Decimal(1_000_000)
    )
    return total_seconds / Decimal(86400)


def compute_validation_success(
    *, supporting_evidence_count: int, params: EdgeLifecycleParameters
) -> Decimal:
    """`docs/62` §9.2: a saturating function of accumulated evidence."""
    return min(
        Decimal(1),
        Decimal(supporting_evidence_count) / Decimal(params.evidence_reference_count),
    )


def compute_historical_persistence(
    *, edge_created_at: datetime, at: datetime, params: EdgeLifecycleParameters
) -> Decimal:
    """`docs/62` §9.2: a saturating function of edge age."""
    age_days = compute_age_in_days(start=edge_created_at, at=at)
    if age_days <= 0:
        return Decimal(0)
    return min(Decimal(1), age_days / params.persistence_reference_days)


def compute_durability(
    *, validation_success: Decimal, historical_persistence: Decimal
) -> Decimal:
    """`docs/62` §9.2: an even blend of the two internally-derived
    inputs -- disclosed resolution of the instruction's own five-input/
    four-sub-score mismatch (ADR-0046 Context)."""
    return (validation_success + historical_persistence) / Decimal(2)


def compute_health_score(
    *,
    confidence: Decimal,
    stability: Decimal,
    regime_consistency: Decimal,
    durability: Decimal,
    params: EdgeLifecycleParameters,
) -> Decimal:
    """`docs/62` §9.3: a configurable-weight convex combination,
    provably bounded in `[0, 1]` since every summand is itself bounded
    in `[0, 1]` and the four weights are non-negative and sum to
    exactly 1."""
    return (
        params.confidence_weight * confidence
        + params.stability_weight * stability
        + params.regime_consistency_weight * regime_consistency
        + params.durability_weight * durability
    )


def record_health_evaluation(
    *,
    edge_id: str,
    confidence: Decimal,
    stability: Decimal,
    regime_consistency: Decimal,
    at: datetime,
    edge_health_id: str | None = None,
    params: EdgeLifecycleParameters | None = None,
) -> repository.EdgeHealth:
    """`docs/62` §5.4. Raises `LookupError` if `edge_id` does not
    exist, `EdgeLifecycleError` if the edge is already `retired`,
    `ValueError` if any of `confidence`/`stability`/`regime_consistency`
    is outside `[0, 1]`. Advances the edge's own lifecycle by at most
    one step, based on its status *before* this call (`docs/62` §5.4)."""
    current = repository.assemble_edge(edge_id)
    if current.status == "retired":
        raise EdgeLifecycleError(
            "record_health_evaluation requires a non-retired edge, got 'retired'"
        )
    resolved_params = params or EdgeLifecycleParameters()

    for value, name in (
        (confidence, "confidence"),
        (stability, "stability"),
        (regime_consistency, "regime_consistency"),
    ):
        if not (Decimal(0) <= value <= Decimal(1)):
            raise ValueError(f"{name} must be between 0 and 1 inclusive, got {value}")

    supporting_evidence_count = len(repository.list_edge_evidence(edge_id))
    validation_success = compute_validation_success(
        supporting_evidence_count=supporting_evidence_count, params=resolved_params
    )
    historical_persistence = compute_historical_persistence(
        edge_created_at=current.created_at, at=at, params=resolved_params
    )
    durability = compute_durability(
        validation_success=validation_success,
        historical_persistence=historical_persistence,
    )
    health_score = compute_health_score(
        confidence=confidence,
        stability=stability,
        regime_consistency=regime_consistency,
        durability=durability,
        params=resolved_params,
    )

    prior_history = repository.list_edge_health_history(edge_id)
    version = len(prior_history) + 1

    resolved_edge_health_id = edge_health_id or new_id()
    repository.insert_edge_health(
        edge_health_id=resolved_edge_health_id,
        edge_id=edge_id,
        health_score=health_score,
        confidence=confidence,
        stability=stability,
        durability=durability,
        regime_consistency=regime_consistency,
        supporting_evidence_count=supporting_evidence_count,
        last_validation=at,
        version=version,
        created_at=at,
    )
    events.record_event(
        edge_id=edge_id,
        kind="EdgeHealthUpdated",
        payload={
            "edge_health_id": resolved_edge_health_id,
            "health_score": str(health_score),
        },
        recorded_at=at,
    )

    if (
        current.status == "validated"
        and health_score >= resolved_params.activation_threshold
    ):
        events.record_event(
            edge_id=edge_id, kind="EdgeActivated", payload={}, recorded_at=at
        )
    elif current.status == "active":
        # docs/62 §5.4: the one ADR-invented promotion rule -- the
        # first health evaluation recorded against an Active edge
        # automatically starts monitoring (ADR-0046 Context). Fires
        # only once per edge, since the status is "monitoring" (not
        # "active") for every subsequent evaluation.
        events.record_event(
            edge_id=edge_id, kind="EdgeMonitoringStarted", payload={}, recorded_at=at
        )
    elif (
        current.status == "monitoring"
        and health_score < resolved_params.weakening_threshold
    ):
        events.record_event(
            edge_id=edge_id, kind="EdgeWeakeningDetected", payload={}, recorded_at=at
        )
    elif current.status == "weakening":
        new_health = repository.assemble_edge_health(resolved_edge_health_id)
        consecutive_weak = 0
        for record in reversed((*prior_history, new_health)):
            if record.health_score < resolved_params.weakening_threshold:
                consecutive_weak += 1
            else:
                break
        if consecutive_weak >= resolved_params.weakening_persistence:
            events.record_event(
                edge_id=edge_id, kind="EdgeReviewStarted", payload={}, recorded_at=at
            )
    elif (
        current.status == "under_review"
        and health_score < resolved_params.retirement_threshold
    ):
        events.record_event(
            edge_id=edge_id,
            kind="EdgeRetired",
            payload={
                "reason": "automatic: health below retirement_threshold while "
                "under review"
            },
            recorded_at=at,
        )

    return repository.assemble_edge_health(resolved_edge_health_id)
