"""`publish_allocation_set`/`archive_allocation_set` -- the two
lifecycle operations beyond `register_allocation_set` itself (`docs/66`
§5.4, ADR-0050). `archive_allocation_set` is the universal escape
hatch, legal from any non-terminal status, mirroring
`research.explainability.archive_explanation`'s identical precedent.
"""

from datetime import datetime

from aurum_core.common.time import require_utc
from aurum_core.portfolio.capital_allocation import events, repository
from aurum_core.portfolio.capital_allocation.lifecycle import (
    assert_legal_allocation_transition,
)


def publish_allocation_set(
    *, allocation_set_id: str, at: datetime
) -> repository.AllocationSet:
    """`docs/66` §5.4. Requires the allocation set to exist and be in
    status `calculated`."""
    require_utc(at, field_name="at")
    allocation_set = repository.assemble_allocation_set(allocation_set_id)
    assert_legal_allocation_transition(allocation_set.status, "published")
    events.record_event(
        allocation_set_id=allocation_set_id,
        kind="AllocationPublished",
        payload={},
        recorded_at=at,
    )
    return repository.assemble_allocation_set(allocation_set_id)


def archive_allocation_set(
    *, allocation_set_id: str, at: datetime, reason: str
) -> repository.AllocationSet:
    """`docs/66` §5.4. Legal from any non-terminal status. Requires a
    non-blank `reason`."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    require_utc(at, field_name="at")
    allocation_set = repository.assemble_allocation_set(allocation_set_id)
    assert_legal_allocation_transition(allocation_set.status, "archived")
    events.record_event(
        allocation_set_id=allocation_set_id,
        kind="AllocationArchived",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_allocation_set(allocation_set_id)
