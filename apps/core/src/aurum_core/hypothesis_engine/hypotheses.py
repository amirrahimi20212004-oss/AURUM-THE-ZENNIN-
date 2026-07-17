"""The one-shot creation entry point plus Priority Assignment
(`docs/46` §5.2/§5.3): `create_hypothesis` reaches only the **first**
status (`proposed`) -- every subsequent transition lives in
`monitoring.py`, mirroring `relationship_discovery.discovery`(candidate
only)/`relationship_discovery.monitoring`(everything else)'s identical
split. Unlike `relationship_discovery.discover_relationship`'s
structural refusal of statistically insignificant candidates,
`create_hypothesis` always registers -- there is no significance
threshold to gate against here; the actual validation work is
explicitly the job of a future, separate Validation Engine.
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.hypothesis_engine import events, repository
from aurum_core.hypothesis_engine.lifecycle import LifecycleError, Origin
from aurum_core.hypothesis_engine.priorities import (
    PriorityFactors,
    PriorityWeights,
    compute_effective_priority,
)

_DEFAULT_WEIGHTS = PriorityWeights()


def create_hypothesis(
    *,
    title: str,
    description: str,
    research_domain: str,
    origin: Origin,
    hypothesis_id: str | None = None,
    related_assets: tuple[str, ...] = (),
    related_relationships: tuple[str, ...] = (),
    confidence_score: Decimal | None = None,
    notes: str | None = None,
    created_at: datetime,
) -> repository.Hypothesis:
    """`docs/46` §5.2. Always registers -- no significance gate exists
    this milestone (ADR-0030 Consequences item 2)."""
    resolved_id = hypothesis_id or new_id()
    repository.insert_hypothesis(
        hypothesis_id=resolved_id,
        title=title,
        description=description,
        research_domain=research_domain,
        origin=origin,
        related_assets=related_assets,
        related_relationships=related_relationships,
        created_at=created_at,
        notes=notes,
    )
    events.record_event(
        hypothesis_id=resolved_id,
        kind="CREATED",
        payload={
            "title": title,
            "research_domain": research_domain,
            "origin": origin,
            "confidence_score": (
                str(confidence_score) if confidence_score is not None else None
            ),
        },
        recorded_at=created_at,
    )
    return repository.assemble_hypothesis(resolved_id)


def assign_priority(
    *,
    hypothesis_id: str,
    at: datetime,
    manual_priority: Decimal,
    evidence_strength: Decimal | None = None,
    relationship_confidence: Decimal | None = None,
    weights: PriorityWeights = _DEFAULT_WEIGHTS,
) -> repository.Hypothesis:
    """`docs/46` §5.2/§7. Legal any time before `archived`. Derives
    `research_freshness_days`/`supporting_observation_count` internally
    from the hypothesis's own already-persisted state -- no external
    input needed for either (ADR-0030 Decision)."""
    current = repository.assemble_hypothesis(hypothesis_id)
    if current.status == "archived":
        raise LifecycleError(
            f"cannot assign priority to an archived hypothesis {hypothesis_id!r}"
        )

    research_freshness_days = Decimal((at - current.created_at).days)
    factors = PriorityFactors(
        manual_priority=manual_priority,
        evidence_strength=evidence_strength,
        relationship_confidence=relationship_confidence,
        research_freshness_days=research_freshness_days,
        supporting_observation_count=len(current.evidence_references),
    )
    priority_score = compute_effective_priority(factors, weights=weights)

    events.record_event(
        hypothesis_id=hypothesis_id,
        kind="PRIORITY_ASSIGNED",
        payload={
            "priority_score": str(priority_score),
            "manual_priority": str(manual_priority),
            "evidence_strength": (
                str(evidence_strength) if evidence_strength is not None else None
            ),
            "relationship_confidence": (
                str(relationship_confidence)
                if relationship_confidence is not None
                else None
            ),
        },
        recorded_at=at,
    )
    return repository.assemble_hypothesis(hypothesis_id)
