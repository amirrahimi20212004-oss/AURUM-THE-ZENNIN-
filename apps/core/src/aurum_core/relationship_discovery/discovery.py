"""The one-shot discovery entry point (`docs/45` §5.2): validate ->
score -> register. If validation fails, **nothing is persisted** -- the
same "structurally refuses" discipline `research.experiments`/
`discovery`'s promotion gates already use, so the platform never
accumulates junk rows for statistically insignificant asset pairs.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.relationship_discovery import events, repository
from aurum_core.relationship_discovery.lifecycle import RelationshipType
from aurum_core.relationship_discovery.scoring import (
    compute_confidence_score,
    compute_stability_score,
    compute_strength_score,
)
from aurum_core.relationship_discovery.validation import (
    ValidationParameters,
    ValidationResult,
    validate_relationship_candidate,
)

_DEFAULT_PARAMS = ValidationParameters()


@dataclass(frozen=True, slots=True, kw_only=True)
class DiscoveryOutcome:
    registered: bool
    relationship: repository.Relationship | None
    validation: ValidationResult


def discover_relationship(
    *,
    asset_a: str,
    asset_b: str,
    relationship_type: RelationshipType,
    metric_value: Decimal,
    sample_size: int,
    discovered_at: datetime,
    relationship_id: str | None = None,
    stability_history: tuple[Decimal, ...] = (),
    notes: str | None = None,
    validation_params: ValidationParameters = _DEFAULT_PARAMS,
    confidence_target_sample_size: int = 100,
) -> DiscoveryOutcome:
    """`docs/45` §5.2. `metric_value` must already be on a comparable,
    bounded scale (ADR-0029 Decision) -- this function does not itself
    decide which raw statistic "is" the metric for `relationship_type`."""
    validation = validate_relationship_candidate(
        metric_value=metric_value, sample_size=sample_size, params=validation_params
    )
    if not validation.passed:
        return DiscoveryOutcome(
            registered=False, relationship=None, validation=validation
        )

    resolved_id = relationship_id or new_id()
    strength_score = compute_strength_score(metric_value)
    stability_score = compute_stability_score(stability_history)
    confidence_score = compute_confidence_score(
        sample_size, target_sample_size=confidence_target_sample_size
    )

    repository.insert_relationship(
        relationship_id=resolved_id,
        asset_a=asset_a,
        asset_b=asset_b,
        relationship_type=relationship_type,
        discovered_at=discovered_at,
        notes=notes,
    )
    events.record_event(
        relationship_id=resolved_id,
        kind="DISCOVERED",
        payload={
            "asset_a": asset_a,
            "asset_b": asset_b,
            "relationship_type": relationship_type,
            "metric_value": str(metric_value),
            "sample_size": sample_size,
            "strength_score": str(strength_score),
            "stability_score": (
                str(stability_score) if stability_score is not None else None
            ),
            "confidence_score": str(confidence_score),
        },
        recorded_at=discovered_at,
    )
    return DiscoveryOutcome(
        registered=True,
        relationship=repository.assemble_relationship(resolved_id),
        validation=validation,
    )
