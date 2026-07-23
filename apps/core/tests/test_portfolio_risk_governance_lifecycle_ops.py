"""`portfolio.risk_governance.lifecycle_ops.archive_risk_review` tests.
Requires a real Postgres with migrations applied. `rank_opportunities()`
is called exactly once for this whole file
(`[[aurum-test-isolation-pattern]]`).
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio.capital_allocation import register_allocation_set
from aurum_core.portfolio.risk_governance import repository
from aurum_core.portfolio.risk_governance.generation import register_risk_review
from aurum_core.portfolio.risk_governance.lifecycle import RiskReviewLifecycleError
from aurum_core.portfolio.risk_governance.lifecycle_ops import archive_risk_review
from aurum_core.research.edge_lifecycle import record_health_evaluation, register_edge
from aurum_core.research.opportunity_ranking import (
    evaluate_opportunity,
    rank_opportunities,
    register_opportunity,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "ops-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_opportunity(i: int) -> str:
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.5") + D(str(i)) * D("0.05"),
        stability=D("0.5"),
        regime_consistency=D("0.6"),
        at=_NOW,
    )
    opportunity_id = _id("opp")
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    return opportunity_id


_POOL_IDS = tuple(_new_opportunity(i) for i in range(3))
_SINGLE_ID = _new_opportunity(0)

rank_opportunities(at=_NOW)

_CYCLE = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS)
_ALLOCATION_SET_ID = _CYCLE.allocation_set.allocation_set_id

_REJECTED_CYCLE = register_allocation_set(
    at=_NOW, opportunity_ids=(_SINGLE_ID,), cash_reserve_weight=D("0.20")
)
_REJECTED_ALLOCATION_SET_ID = _REJECTED_CYCLE.allocation_set.allocation_set_id


def test_archive_raises_for_unknown_risk_review_id() -> None:
    with pytest.raises(LookupError):
        archive_risk_review(
            risk_review_id=f"nonexistent-{uuid4().hex[:12]}", at=_NOW, reason="cleanup"
        )


def test_archive_rejects_blank_reason() -> None:
    result = register_risk_review(allocation_set_id=_ALLOCATION_SET_ID, at=_NOW)
    with pytest.raises(ValueError, match="reason"):
        archive_risk_review(
            risk_review_id=result.risk_review.risk_review_id, at=_NOW, reason="   "
        )


def test_archive_from_approved_status_succeeds() -> None:
    result = register_risk_review(allocation_set_id=_ALLOCATION_SET_ID, at=_NOW)
    archived = archive_risk_review(
        risk_review_id=result.risk_review.risk_review_id,
        at=_NOW,
        reason="no longer relevant",
    )
    assert archived.status == "archived"


def test_archive_from_rejected_status_succeeds() -> None:
    result = register_risk_review(
        allocation_set_id=_REJECTED_ALLOCATION_SET_ID, at=_NOW
    )
    assert result.decision.outcome == "rejected"
    archived = archive_risk_review(
        risk_review_id=result.risk_review.risk_review_id,
        at=_NOW,
        reason="stale rejection",
    )
    assert archived.status == "archived"


def test_archive_from_superseded_status_succeeds() -> None:
    first = register_risk_review(allocation_set_id=_ALLOCATION_SET_ID, at=_NOW)
    register_risk_review(allocation_set_id=_ALLOCATION_SET_ID, at=_NOW)
    refreshed_first = repository.assemble_risk_review(first.risk_review.risk_review_id)
    assert refreshed_first.status == "superseded"
    archived = archive_risk_review(
        risk_review_id=first.risk_review.risk_review_id,
        at=_NOW,
        reason="cleaning up old superseded review",
    )
    assert archived.status == "archived"


def test_archive_is_idempotent_error_on_second_call() -> None:
    result = register_risk_review(allocation_set_id=_ALLOCATION_SET_ID, at=_NOW)
    archive_risk_review(
        risk_review_id=result.risk_review.risk_review_id,
        at=_NOW,
        reason="first archive",
    )
    with pytest.raises(RiskReviewLifecycleError, match="terminal"):
        archive_risk_review(
            risk_review_id=result.risk_review.risk_review_id,
            at=_NOW,
            reason="second archive",
        )


def test_archive_records_reason_in_event_payload() -> None:
    from aurum_core.portfolio.risk_governance.events import list_events_for_risk_review

    result = register_risk_review(allocation_set_id=_ALLOCATION_SET_ID, at=_NOW)
    archive_risk_review(
        risk_review_id=result.risk_review.risk_review_id,
        at=_NOW,
        reason="a specific documented reason",
    )
    events = list_events_for_risk_review(result.risk_review.risk_review_id)
    archived_events = [e for e in events if e.kind == "RiskReviewArchived"]
    assert len(archived_events) == 1
    assert archived_events[0].payload["reason"] == "a specific documented reason"


def test_archive_rejects_naive_datetime() -> None:
    result = register_risk_review(allocation_set_id=_ALLOCATION_SET_ID, at=_NOW)
    with pytest.raises(ValueError):
        archive_risk_review(
            risk_review_id=result.risk_review.risk_review_id,
            at=datetime(2026, 1, 1),
            reason="naive time",
        )


def test_archive_preserves_the_reviews_other_fields() -> None:
    result = register_risk_review(allocation_set_id=_ALLOCATION_SET_ID, at=_NOW)
    archived = archive_risk_review(
        risk_review_id=result.risk_review.risk_review_id,
        at=_NOW,
        reason="preserve fields",
    )
    assert archived.risk_review_id == result.risk_review.risk_review_id
    assert archived.allocation_set_id == result.risk_review.allocation_set_id
    assert archived.version == result.risk_review.version
    assert (
        archived.overall_governance_score == result.risk_review.overall_governance_score
    )


def test_archive_does_not_affect_a_sibling_reviews_status() -> None:
    approved_result = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_ID, at=_NOW
    )
    rejected_result = register_risk_review(
        allocation_set_id=_REJECTED_ALLOCATION_SET_ID, at=_NOW
    )
    archive_risk_review(
        risk_review_id=approved_result.risk_review.risk_review_id,
        at=_NOW,
        reason="archiving only this one",
    )
    untouched = repository.assemble_risk_review(
        rejected_result.risk_review.risk_review_id
    )
    assert untouched.status == "rejected"


def test_archive_appends_to_existing_events_rather_than_replacing_them() -> None:
    from aurum_core.portfolio.risk_governance.events import list_events_for_risk_review

    result = register_risk_review(allocation_set_id=_ALLOCATION_SET_ID, at=_NOW)
    before_kinds = [
        e.kind for e in list_events_for_risk_review(result.risk_review.risk_review_id)
    ]
    archive_risk_review(
        risk_review_id=result.risk_review.risk_review_id, at=_NOW, reason="append test"
    )
    after_kinds = [
        e.kind for e in list_events_for_risk_review(result.risk_review.risk_review_id)
    ]
    assert after_kinds[: len(before_kinds)] == before_kinds
    assert after_kinds[-1] == "RiskReviewArchived"


def test_archive_reason_is_stored_verbatim_without_stripping() -> None:
    from aurum_core.portfolio.risk_governance.events import list_events_for_risk_review

    result = register_risk_review(allocation_set_id=_ALLOCATION_SET_ID, at=_NOW)
    padded_reason = "  padded reason with surrounding whitespace  "
    archive_risk_review(
        risk_review_id=result.risk_review.risk_review_id, at=_NOW, reason=padded_reason
    )
    events = list_events_for_risk_review(result.risk_review.risk_review_id)
    archived_event = next(e for e in events if e.kind == "RiskReviewArchived")
    assert archived_event.payload["reason"] == padded_reason


def test_archive_two_different_allocation_sets_independently() -> None:
    approved_result = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_ID, at=_NOW
    )
    rejected_result = register_risk_review(
        allocation_set_id=_REJECTED_ALLOCATION_SET_ID, at=_NOW
    )
    archived_approved = archive_risk_review(
        risk_review_id=approved_result.risk_review.risk_review_id,
        at=_NOW,
        reason="first",
    )
    archived_rejected = archive_risk_review(
        risk_review_id=rejected_result.risk_review.risk_review_id,
        at=_NOW,
        reason="second",
    )
    assert archived_approved.status == "archived"
    assert archived_rejected.status == "archived"
