"""`archive_risk_review` -- the one lifecycle operation beyond
`register_risk_review` itself (`docs/67` §5.5, ADR-0051). The universal
escape hatch, legal from any non-terminal status, mirroring
`capital_allocation.archive_allocation_set`'s identical precedent.
There is deliberately no separate `approve_risk_review`/
`reject_risk_review` operation -- the governance decision is rendered
atomically inside `register_risk_review` itself, never a later,
separate, overridable act (ADR-0051 Context: "No downstream component
may bypass a rejected Risk Review" -- a decision requiring a second,
optional step to take effect would be exactly such a bypassable gap).
"""

from datetime import datetime

from aurum_core.common.time import require_utc
from aurum_core.portfolio.risk_governance import events, repository
from aurum_core.portfolio.risk_governance.lifecycle import (
    assert_legal_risk_review_transition,
)


def archive_risk_review(
    *, risk_review_id: str, at: datetime, reason: str
) -> repository.RiskReview:
    """`docs/67` §5.5. Legal from any non-terminal status. Requires a
    non-blank `reason`."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    require_utc(at, field_name="at")
    review = repository.assemble_risk_review(risk_review_id)
    assert_legal_risk_review_transition(review.status, "archived")
    events.record_event(
        risk_review_id=risk_review_id,
        kind="RiskReviewArchived",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_risk_review(risk_review_id)
