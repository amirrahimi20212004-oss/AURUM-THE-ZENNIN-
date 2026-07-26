"""Read-only fact gathering across Research, Portfolio, Validation, Risk
and Decision Authorization (`docs/70` §5, ADR-0054). Every field here is
read verbatim from an already-governed sibling module's own public
interface -- `operator_intelligence` never fabricates a fact and never
calls a mutator on any of the five consumed modules.

`gather_operator_facts(as_of=...)` is the single fact-gathering entry
point for both a live session (`as_of` effectively now) and a historical
`OperatorTimeline` reconstruction (`as_of` in the past) -- the identical
function serves both, always filtering to entities whose own immutable
`created_at` is `<= as_of`, which makes the "live" and "historical" code
paths structurally the same, never two divergent implementations.

**Bounded-cost discipline, extending the Milestone 47 lesson
(`[[aurum-test-isolation-pattern]]`)**: the *live* path (the dominant
case) uses each sibling module's own O(1) `get_latest_*`/`get_current_*`
query directly. A genuine historical query (`as_of` older than the true
latest row) falls back to a *per-target-scoped* `list_*_for_*` call
(risk reviews/decisions are scoped to one `allocation_set_id`, so their
own history is naturally small) -- filtered client-side, exactly once
per entity kind. `AllocationSet` itself is the one exception: it is a
**global singleton** with no per-target scoping key (ADR-0050 Context),
so its own full history is platform-wide and unbounded -- reading it in
full would reproduce the identical class of cost the Milestone 47 fix
eliminated for `get_latest_ranking_for_opportunity`. `_allocation_set_as_of`
therefore never falls back to a full scan; a request for an `as_of`
older than the current live `AllocationSet` honestly reports
insufficient evidence (`None`) rather than paying that cost.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.common.time import require_utc
from aurum_core.portfolio.capital_allocation import (
    Allocation,
    AllocationConstraint,
    AllocationSet,
)
from aurum_core.portfolio.capital_allocation import (
    get_current_allocation_set as _get_current_allocation_set,
)
from aurum_core.portfolio.capital_allocation import (
    list_allocations_for_set as _list_allocations_for_set,
)
from aurum_core.portfolio.capital_allocation import (
    list_constraints_for_allocation_set as _list_constraints_for_allocation_set,
)
from aurum_core.portfolio.decision_authorization import Decision
from aurum_core.portfolio.decision_authorization import (
    get_current_decision_for_allocation_set as _get_current_decision_for_allocation_set,
)
from aurum_core.portfolio.decision_authorization import (
    list_decisions_for_allocation_set as _list_decisions_for_allocation_set,
)
from aurum_core.portfolio.risk_governance import RiskDecision, RiskReview, RiskViolation
from aurum_core.portfolio.risk_governance import (
    get_current_risk_review_for_allocation_set as _get_current_risk_review_for_allocation_set,
)
from aurum_core.portfolio.risk_governance import (
    get_decision_for_review as _get_decision_for_review,
)
from aurum_core.portfolio.risk_governance import (
    list_risk_reviews_for_allocation_set as _list_risk_reviews_for_allocation_set,
)
from aurum_core.portfolio.risk_governance import (
    list_violations_for_review as _list_violations_for_review,
)
from aurum_core.research.edge_lifecycle import Edge, EdgeHealth
from aurum_core.research.edge_lifecycle import assemble_edge as _assemble_edge
from aurum_core.research.edge_lifecycle import (
    get_latest_edge_health as _get_latest_edge_health,
)
from aurum_core.research.opportunity_ranking import Opportunity, OpportunityRanking
from aurum_core.research.opportunity_ranking import (
    assemble_opportunity as _assemble_opportunity,
)
from aurum_core.research.opportunity_ranking import (
    get_latest_ranking_for_opportunity as _get_latest_ranking_for_opportunity,
)
from aurum_core.research.validation_science import ValidationStudy
from aurum_core.research.validation_science import (
    get_latest_validation_study_for_target as _get_latest_validation_study_for_target,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class OperatorEvidenceInput:
    """Every fact genuinely unavailable to this module's own five
    consumed sources -- always caller-supplied, never fabricated,
    mirroring `validation_science.facts.ValidationEvidenceInput`'s own
    "caller-supplied, never fetched" precedent for evidence this
    platform does not itself persist at this abstraction level."""

    market_data_freshness_minutes: int | None = None
    """Minutes since the last live market-data tick. Genuinely
    unavailable here -- `operator_intelligence` never imports
    `marketdata` (ADR-0054 Context: Operator Intelligence never forms a
    market opinion, it only aggregates already-governed research/
    portfolio/validation/risk/decision outputs)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class OperatorFacts:
    """The complete, immutable bundle of already-governed facts one
    `OperatorSession`/`OperatorSnapshot` is built from. Every field is
    either `None` (genuinely absent -- an explicit insufficient-evidence
    state, never fabricated) or a real row/tuple of rows read verbatim
    from a sibling module."""

    as_of: datetime
    allocation_set: AllocationSet | None
    allocations: tuple[Allocation, ...]
    allocation_constraints: tuple[AllocationConstraint, ...]
    risk_review: RiskReview | None
    risk_violations: tuple[RiskViolation, ...]
    risk_decision: RiskDecision | None
    decision: Decision | None
    opportunities: dict[str, Opportunity]
    opportunity_rankings: dict[str, OpportunityRanking]
    edges: dict[str, Edge]
    edge_health: dict[str, EdgeHealth]
    opportunity_validations: dict[str, ValidationStudy]
    evidence: OperatorEvidenceInput


def _allocation_set_as_of(as_of: datetime) -> AllocationSet | None:
    """`AllocationSet` is a **global singleton** with no per-target
    scoping key (ADR-0050 Context) -- its own `list_all_allocation_sets`
    returns the platform's *entire* allocation-set history, unbounded,
    which grows by one row on every single allocation cycle any
    milestone's own test suite has ever run. A genuine historical
    lookup (`as_of` older than the current latest) has no cheap
    point-in-time query available through `capital_allocation`'s own
    public interface -- rather than pay an O(platform-wide history)
    scan (the identical class of cost the Milestone 47 fix eliminated
    for `get_latest_ranking_for_opportunity`, `[[aurum-test-isolation
    -pattern]]`), this function honestly reports "insufficient
    evidence" (`None`) once the O(1) fast path is exhausted."""
    latest = _get_current_allocation_set()
    if latest is not None and latest.created_at <= as_of:
        return latest
    return None


def _risk_review_as_of(allocation_set_id: str, as_of: datetime) -> RiskReview | None:
    latest = _get_current_risk_review_for_allocation_set(allocation_set_id)
    if latest is not None and latest.created_at <= as_of:
        return latest
    candidates = [
        r
        for r in _list_risk_reviews_for_allocation_set(allocation_set_id)
        if r.created_at <= as_of
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda r: r.version)


def _decision_as_of(allocation_set_id: str, as_of: datetime) -> Decision | None:
    latest = _get_current_decision_for_allocation_set(allocation_set_id)
    if latest is not None and latest.created_at <= as_of:
        return latest
    candidates = [
        d
        for d in _list_decisions_for_allocation_set(allocation_set_id)
        if d.created_at <= as_of
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda d: d.version)


def _ranking_as_of(opportunity_id: str, as_of: datetime) -> OpportunityRanking | None:
    latest = _get_latest_ranking_for_opportunity(opportunity_id)
    if latest is not None and latest.created_at <= as_of:
        return latest
    return None


def _validation_as_of(
    *, target_type: str, target_id: str, as_of: datetime
) -> ValidationStudy | None:
    latest = _get_latest_validation_study_for_target(
        target_type=target_type, target_id=target_id
    )
    if latest is not None and latest.created_at <= as_of:
        return latest
    return None


def gather_operator_facts(
    *, as_of: datetime, evidence: OperatorEvidenceInput | None = None
) -> OperatorFacts:
    """`docs/70` §5. Never raises for a target that does not (yet) have
    an allocation set/risk review/decision -- every such field is simply
    `None`, an explicit insufficient-evidence state the readiness engine
    reads directly."""
    require_utc(as_of, field_name="as_of")
    resolved_evidence = evidence if evidence is not None else OperatorEvidenceInput()

    allocation_set = _allocation_set_as_of(as_of)
    allocations: tuple[Allocation, ...] = ()
    allocation_constraints: tuple[AllocationConstraint, ...] = ()
    risk_review: RiskReview | None = None
    risk_violations: tuple[RiskViolation, ...] = ()
    risk_decision: RiskDecision | None = None
    decision: Decision | None = None
    opportunities: dict[str, Opportunity] = {}
    opportunity_rankings: dict[str, OpportunityRanking] = {}
    edges: dict[str, Edge] = {}
    edge_health: dict[str, EdgeHealth] = {}
    opportunity_validations: dict[str, ValidationStudy] = {}

    if allocation_set is not None:
        allocations = tuple(
            a
            for a in _list_allocations_for_set(allocation_set.allocation_set_id)
            if a.created_at <= as_of
        )
        allocation_constraints = tuple(
            c
            for c in _list_constraints_for_allocation_set(
                allocation_set.allocation_set_id
            )
            if c.created_at <= as_of
        )
        risk_review = _risk_review_as_of(allocation_set.allocation_set_id, as_of)
        if risk_review is not None:
            risk_violations = tuple(
                v
                for v in _list_violations_for_review(risk_review.risk_review_id)
                if v.created_at <= as_of
            )
            candidate_risk_decision = _get_decision_for_review(
                risk_review.risk_review_id
            )
            if (
                candidate_risk_decision is not None
                and candidate_risk_decision.created_at <= as_of
            ):
                risk_decision = candidate_risk_decision
        decision = _decision_as_of(allocation_set.allocation_set_id, as_of)

        for allocation in allocations:
            opportunity_id = allocation.opportunity_id
            edge_id = allocation.edge_id
            opportunities[opportunity_id] = _assemble_opportunity(opportunity_id)
            ranking = _ranking_as_of(opportunity_id, as_of)
            if ranking is not None:
                opportunity_rankings[opportunity_id] = ranking
            edges[edge_id] = _assemble_edge(edge_id)
            health = _get_latest_edge_health(edge_id)
            if health is not None and health.created_at <= as_of:
                edge_health[edge_id] = health
            validation = _validation_as_of(
                target_type="opportunity", target_id=opportunity_id, as_of=as_of
            )
            if validation is not None:
                opportunity_validations[opportunity_id] = validation

    return OperatorFacts(
        as_of=as_of,
        allocation_set=allocation_set,
        allocations=allocations,
        allocation_constraints=allocation_constraints,
        risk_review=risk_review,
        risk_violations=risk_violations,
        risk_decision=risk_decision,
        decision=decision,
        opportunities=opportunities,
        opportunity_rankings=opportunity_rankings,
        edges=edges,
        edge_health=edge_health,
        opportunity_validations=opportunity_validations,
        evidence=resolved_evidence,
    )
