"""`publish_decision`/`archive_decision` -- the two lifecycle operations
beyond `register_decision` itself (`docs/68` §5.5, ADR-0052). Mirrors
`capital_allocation.publish_allocation_set`/`.archive_allocation_set`'s
identical two-operation shape exactly: publication is a distinct,
separately-invoked act (never decided automatically inside
`register_decision`), and `archive_decision` is the universal escape
hatch, legal from any non-terminal status.
"""

from datetime import datetime

from aurum_core.common.time import require_utc
from aurum_core.portfolio.decision_authorization import events, repository
from aurum_core.portfolio.decision_authorization.lifecycle import (
    assert_legal_decision_transition,
)


def publish_decision(*, decision_id: str, at: datetime) -> repository.Decision:
    """`docs/68` §5.5. Requires the decision to exist and be in status
    `approved`."""
    require_utc(at, field_name="at")
    decision = repository.assemble_decision(decision_id)
    assert_legal_decision_transition(decision.status, "published")
    events.record_event(
        decision_id=decision_id, kind="DecisionPublished", payload={}, recorded_at=at
    )
    return repository.assemble_decision(decision_id)


def archive_decision(
    *, decision_id: str, at: datetime, reason: str
) -> repository.Decision:
    """`docs/68` §5.5. Legal from any non-terminal status. Requires a
    non-blank `reason`."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    require_utc(at, field_name="at")
    decision = repository.assemble_decision(decision_id)
    assert_legal_decision_transition(decision.status, "archived")
    events.record_event(
        decision_id=decision_id,
        kind="DecisionArchived",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_decision(decision_id)
