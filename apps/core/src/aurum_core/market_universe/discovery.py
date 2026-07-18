"""The one-shot relationship discovery entry point (`docs/50` §5.2):
`discover_relationship` reaches only the first status (`discovered`).
Unlike `relationship_discovery.discover_relationship`, this function
contains no strength/sample-size validation gate -- deciding whether a
relationship is statistically real is exactly the calculation this
milestone is forbidden from implementing (ADR-0034 Context). It always
registers a syntactically valid, existing market pair.
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.market_universe import events, repository
from aurum_core.market_universe.validation import (
    validate_confidence_score,
    validate_half_life,
    validate_stability_score,
)


def discover_relationship(
    *,
    market_a_id: str,
    market_b_id: str,
    relationship_type: str,
    discovered_at: datetime,
    confidence_score: Decimal | None = None,
    stability_score: Decimal | None = None,
    half_life: Decimal | None = None,
    relationship_id: str | None = None,
    notes: str | None = None,
) -> repository.Relationship:
    """`docs/50` §5.2. `market_a_id`/`market_b_id` must already exist in
    this module's own `Market` repository (ADR-0034 Decision) -- a
    `LookupError` is raised otherwise, never a silently-created dangling
    reference."""
    if market_a_id == market_b_id:
        raise ValueError("market_a_id and market_b_id must be different markets")
    if repository.get_market_row(market_a_id) is None:
        raise LookupError(f"no market {market_a_id!r}")
    if repository.get_market_row(market_b_id) is None:
        raise LookupError(f"no market {market_b_id!r}")
    if confidence_score is not None:
        validate_confidence_score(confidence_score)
    if stability_score is not None:
        validate_stability_score(stability_score)
    if half_life is not None:
        validate_half_life(half_life)

    resolved_id = relationship_id or new_id()
    repository.insert_relationship(
        relationship_id=resolved_id,
        market_a_id=market_a_id,
        market_b_id=market_b_id,
        relationship_type=relationship_type,
        discovered_at=discovered_at,
        notes=notes,
    )
    events.record_relationship_event(
        relationship_id=resolved_id,
        kind="DISCOVERED",
        payload={
            "market_a_id": market_a_id,
            "market_b_id": market_b_id,
            "relationship_type": relationship_type,
            "confidence_score": (
                str(confidence_score) if confidence_score is not None else None
            ),
            "stability_score": (
                str(stability_score) if stability_score is not None else None
            ),
            "half_life": str(half_life) if half_life is not None else None,
        },
        recorded_at=discovered_at,
    )
    return repository.assemble_relationship(resolved_id)
