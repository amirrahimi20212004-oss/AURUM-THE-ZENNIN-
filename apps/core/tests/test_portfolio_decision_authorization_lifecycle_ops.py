"""`portfolio.decision_authorization.lifecycle_ops.publish_decision`/
`.archive_decision` tests. Requires a real Postgres with migrations
applied. `rank_opportunities()` is called exactly once for this whole
file (`[[aurum-test-isolation-pattern]]`).
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio.capital_allocation import register_allocation_set
from aurum_core.portfolio.decision_authorization import repository
from aurum_core.portfolio.decision_authorization.events import (
    list_events_for_decision,
)
from aurum_core.portfolio.decision_authorization.generation import register_decision
from aurum_core.portfolio.decision_authorization.lifecycle import (
    DecisionLifecycleError,
)
from aurum_core.portfolio.decision_authorization.lifecycle_ops import (
    archive_decision,
    publish_decision,
)
from aurum_core.portfolio.risk_governance import register_risk_review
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

_CYCLE_REJECTED = register_allocation_set(
    at=_NOW, opportunity_ids=(_SINGLE_ID,), cash_reserve_weight=D("0.20")
)
_ALLOCATION_SET_REJECTED_ID = _CYCLE_REJECTED.allocation_set.allocation_set_id
_REVIEW_REJECTED = register_risk_review(
    allocation_set_id=_ALLOCATION_SET_REJECTED_ID, at=_NOW
)
_RISK_REVIEW_REJECTED_ID = _REVIEW_REJECTED.risk_review.risk_review_id
assert _REVIEW_REJECTED.decision.outcome == "rejected"

_CYCLE = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS)
_ALLOCATION_SET_ID = _CYCLE.allocation_set.allocation_set_id
_REVIEW = register_risk_review(allocation_set_id=_ALLOCATION_SET_ID, at=_NOW)
_RISK_REVIEW_ID = _REVIEW.risk_review.risk_review_id


def _register() -> repository.Decision:
    return register_decision(
        allocation_set_id=_ALLOCATION_SET_ID, risk_review_id=_RISK_REVIEW_ID, at=_NOW
    ).decision


def _register_rejected() -> repository.Decision:
    return register_decision(
        allocation_set_id=_ALLOCATION_SET_REJECTED_ID,
        risk_review_id=_RISK_REVIEW_REJECTED_ID,
        at=_NOW,
    ).decision


def test_publish_raises_for_unknown_decision_id() -> None:
    with pytest.raises(LookupError):
        publish_decision(decision_id=f"nonexistent-{uuid4().hex[:12]}", at=_NOW)


def test_publish_succeeds_from_approved_status() -> None:
    decision = _register()
    assert decision.status == "approved"
    published = publish_decision(decision_id=decision.decision_id, at=_NOW)
    assert published.status == "published"


def test_publish_rejects_a_rejected_decision() -> None:
    decision = _register_rejected()
    assert decision.status == "rejected"
    with pytest.raises(DecisionLifecycleError):
        publish_decision(decision_id=decision.decision_id, at=_NOW)


def test_publish_twice_raises_illegal_transition() -> None:
    decision = _register()
    publish_decision(decision_id=decision.decision_id, at=_NOW)
    with pytest.raises(DecisionLifecycleError):
        publish_decision(decision_id=decision.decision_id, at=_NOW)


def test_publish_fires_decision_published_event() -> None:
    decision = _register()
    publish_decision(decision_id=decision.decision_id, at=_NOW)
    kinds = [e.kind for e in list_events_for_decision(decision.decision_id)]
    assert kinds[-1] == "DecisionPublished"


def test_publish_rejects_naive_datetime() -> None:
    decision = _register()
    with pytest.raises(ValueError):
        publish_decision(decision_id=decision.decision_id, at=datetime(2026, 1, 1))


def test_archive_raises_for_unknown_decision_id() -> None:
    with pytest.raises(LookupError):
        archive_decision(
            decision_id=f"nonexistent-{uuid4().hex[:12]}", at=_NOW, reason="cleanup"
        )


def test_archive_rejects_blank_reason() -> None:
    decision = _register()
    with pytest.raises(ValueError, match="reason"):
        archive_decision(decision_id=decision.decision_id, at=_NOW, reason="   ")


def test_archive_from_approved_status_succeeds() -> None:
    decision = _register()
    archived = archive_decision(
        decision_id=decision.decision_id, at=_NOW, reason="no longer relevant"
    )
    assert archived.status == "archived"


def test_archive_from_published_status_succeeds() -> None:
    decision = _register()
    publish_decision(decision_id=decision.decision_id, at=_NOW)
    archived = archive_decision(
        decision_id=decision.decision_id, at=_NOW, reason="publication superseded"
    )
    assert archived.status == "archived"


def test_archive_from_rejected_status_succeeds() -> None:
    decision = _register_rejected()
    archived = archive_decision(
        decision_id=decision.decision_id, at=_NOW, reason="stale rejection"
    )
    assert archived.status == "archived"


def test_archive_from_superseded_status_succeeds() -> None:
    first = _register()
    register_decision(
        allocation_set_id=_ALLOCATION_SET_ID, risk_review_id=_RISK_REVIEW_ID, at=_NOW
    )
    refreshed_first = repository.assemble_decision(first.decision_id)
    assert refreshed_first.status == "superseded"
    archived = archive_decision(
        decision_id=first.decision_id, at=_NOW, reason="cleaning up superseded decision"
    )
    assert archived.status == "archived"


def test_archive_is_idempotent_error_on_second_call() -> None:
    decision = _register()
    archive_decision(decision_id=decision.decision_id, at=_NOW, reason="first archive")
    with pytest.raises(DecisionLifecycleError, match="terminal"):
        archive_decision(
            decision_id=decision.decision_id, at=_NOW, reason="second archive"
        )


def test_archive_records_reason_in_event_payload() -> None:
    decision = _register()
    archive_decision(
        decision_id=decision.decision_id,
        at=_NOW,
        reason="a specific documented reason",
    )
    events = list_events_for_decision(decision.decision_id)
    archived_events = [e for e in events if e.kind == "DecisionArchived"]
    assert len(archived_events) == 1
    assert archived_events[0].payload["reason"] == "a specific documented reason"


def test_archive_rejects_naive_datetime() -> None:
    decision = _register()
    with pytest.raises(ValueError):
        archive_decision(
            decision_id=decision.decision_id, at=datetime(2026, 1, 1), reason="naive"
        )


def test_archive_preserves_the_decisions_other_fields() -> None:
    decision = _register()
    archived = archive_decision(
        decision_id=decision.decision_id, at=_NOW, reason="preserve fields"
    )
    assert archived.decision_id == decision.decision_id
    assert archived.allocation_set_id == decision.allocation_set_id
    assert archived.version == decision.version
    assert archived.outcome == decision.outcome
    assert archived.overall_decision_score == decision.overall_decision_score


def test_archive_does_not_affect_a_sibling_decisions_status() -> None:
    approved = _register()
    rejected = _register_rejected()
    archive_decision(
        decision_id=approved.decision_id, at=_NOW, reason="archiving only this one"
    )
    untouched = repository.assemble_decision(rejected.decision_id)
    assert untouched.status == "rejected"


def test_archive_appends_to_existing_events_rather_than_replacing_them() -> None:
    decision = _register()
    before_kinds = [e.kind for e in list_events_for_decision(decision.decision_id)]
    archive_decision(decision_id=decision.decision_id, at=_NOW, reason="append test")
    after_kinds = [e.kind for e in list_events_for_decision(decision.decision_id)]
    assert after_kinds[: len(before_kinds)] == before_kinds
    assert after_kinds[-1] == "DecisionArchived"
