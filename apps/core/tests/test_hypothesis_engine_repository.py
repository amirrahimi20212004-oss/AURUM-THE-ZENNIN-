"""`hypothesis_engine.repository` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.hypothesis_engine.events import record_event
from aurum_core.hypothesis_engine.repository import (
    DuplicateHypothesisError,
    assemble_hypothesis,
    insert_hypothesis,
    list_by_domain,
    list_by_priority,
    list_by_related_asset,
    list_by_relationship,
    list_by_status,
)

_NOW = datetime.now(UTC)


def _hypothesis_id() -> str:
    return f"he-repo-test-{uuid4().hex[:12]}"


def test_insert_hypothesis_creates_row_with_no_events_yet() -> None:
    hypothesis_id = _hypothesis_id()
    insert_hypothesis(
        hypothesis_id=hypothesis_id,
        title="test title",
        description="test description",
        research_domain="cross_asset_relationships",
        origin="manual_research",
        related_assets=("XAUUSD",),
        related_relationships=("rel-1",),
        created_at=_NOW,
        notes="test note",
    )
    hypothesis = assemble_hypothesis(hypothesis_id)
    assert hypothesis.status == "proposed"
    assert hypothesis.validation_count == 0
    assert hypothesis.failure_count == 0
    assert hypothesis.evidence_references == ()
    assert hypothesis.confidence_score is None
    assert hypothesis.priority_score is None
    assert hypothesis.related_assets == ("XAUUSD",)
    assert hypothesis.related_relationships == ("rel-1",)
    assert hypothesis.notes == "test note"


def test_insert_hypothesis_rejects_duplicate_id() -> None:
    hypothesis_id = _hypothesis_id()
    insert_hypothesis(
        hypothesis_id=hypothesis_id,
        title="t",
        description="d",
        research_domain="cross_asset_relationships",
        origin="manual_research",
        related_assets=(),
        related_relationships=(),
        created_at=_NOW,
    )
    with pytest.raises(DuplicateHypothesisError):
        insert_hypothesis(
            hypothesis_id=hypothesis_id,
            title="t2",
            description="d2",
            research_domain="cross_asset_relationships",
            origin="manual_research",
            related_assets=(),
            related_relationships=(),
            created_at=_NOW,
        )


def test_insert_hypothesis_rejects_unknown_origin() -> None:
    with pytest.raises(ValueError, match="origin"):
        insert_hypothesis(
            hypothesis_id=_hypothesis_id(),
            title="t",
            description="d",
            research_domain="cross_asset_relationships",
            origin="not_a_real_origin",  # type: ignore[arg-type]
            related_assets=(),
            related_relationships=(),
            created_at=_NOW,
        )


def test_insert_hypothesis_accepts_arbitrary_research_domain() -> None:
    """`research_domain` is deliberately open -- any non-empty string is
    accepted, satisfying "additional research domains without
    modification" (ADR-0030 Context)."""
    hypothesis_id = _hypothesis_id()
    insert_hypothesis(
        hypothesis_id=hypothesis_id,
        title="t",
        description="d",
        research_domain="some_brand_new_domain_nobody_named_yet",
        origin="manual_research",
        related_assets=(),
        related_relationships=(),
        created_at=_NOW,
    )
    assert (
        assemble_hypothesis(hypothesis_id).research_domain
        == "some_brand_new_domain_nobody_named_yet"
    )


def test_assemble_hypothesis_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_hypothesis(_hypothesis_id())


def test_status_resolves_from_latest_event() -> None:
    hypothesis_id = _hypothesis_id()
    insert_hypothesis(
        hypothesis_id=hypothesis_id,
        title="t",
        description="d",
        research_domain="cross_asset_relationships",
        origin="manual_research",
        related_assets=(),
        related_relationships=(),
        created_at=_NOW,
    )
    record_event(
        hypothesis_id=hypothesis_id,
        kind="CREATED",
        payload={"confidence_score": "0.5"},
        recorded_at=_NOW,
    )
    hypothesis = assemble_hypothesis(hypothesis_id)
    assert hypothesis.status == "proposed"
    assert hypothesis.confidence_score == Decimal("0.5")

    record_event(
        hypothesis_id=hypothesis_id,
        kind="ACCEPTED",
        payload={"accepted_by": "tester"},
        recorded_at=_NOW,
    )
    assert assemble_hypothesis(hypothesis_id).status == "accepted"

    record_event(
        hypothesis_id=hypothesis_id,
        kind="VALIDATION_STARTED",
        payload={},
        recorded_at=_NOW,
    )
    hypothesis = assemble_hypothesis(hypothesis_id)
    assert hypothesis.status == "under_validation"
    assert hypothesis.validation_count == 1

    record_event(
        hypothesis_id=hypothesis_id,
        kind="CONFIRMED",
        payload={"confidence_score": "0.9"},
        recorded_at=_NOW,
    )
    hypothesis = assemble_hypothesis(hypothesis_id)
    assert hypothesis.status == "confirmed"
    assert hypothesis.confidence_score == Decimal("0.9")

    record_event(
        hypothesis_id=hypothesis_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_hypothesis(hypothesis_id).status == "archived"


def test_rejected_increments_failure_count_from_any_source_status() -> None:
    hypothesis_id = _hypothesis_id()
    insert_hypothesis(
        hypothesis_id=hypothesis_id,
        title="t",
        description="d",
        research_domain="cross_asset_relationships",
        origin="manual_research",
        related_assets=(),
        related_relationships=(),
        created_at=_NOW,
    )
    record_event(
        hypothesis_id=hypothesis_id,
        kind="REJECTED",
        payload={"reason": "not sound"},
        recorded_at=_NOW,
    )
    hypothesis = assemble_hypothesis(hypothesis_id)
    assert hypothesis.status == "rejected"
    assert hypothesis.failure_count == 1
    assert hypothesis.validation_count == 0


def test_list_by_domain_filters() -> None:
    marker_domain = f"domain-marker-{uuid4().hex[:8]}"
    hypothesis_id = _hypothesis_id()
    insert_hypothesis(
        hypothesis_id=hypothesis_id,
        title="t",
        description="d",
        research_domain=marker_domain,
        origin="manual_research",
        related_assets=(),
        related_relationships=(),
        created_at=_NOW,
    )
    found = list_by_domain(marker_domain)
    assert [h.hypothesis_id for h in found] == [hypothesis_id]


def test_list_by_status_filters() -> None:
    marker_domain = f"status-marker-{uuid4().hex[:8]}"
    proposed_id = _hypothesis_id()
    insert_hypothesis(
        hypothesis_id=proposed_id,
        title="t",
        description="d",
        research_domain=marker_domain,
        origin="manual_research",
        related_assets=(),
        related_relationships=(),
        created_at=_NOW,
    )
    accepted_id = _hypothesis_id()
    insert_hypothesis(
        hypothesis_id=accepted_id,
        title="t",
        description="d",
        research_domain=marker_domain,
        origin="manual_research",
        related_assets=(),
        related_relationships=(),
        created_at=_NOW,
    )
    record_event(
        hypothesis_id=accepted_id,
        kind="ACCEPTED",
        payload={"accepted_by": "tester"},
        recorded_at=_NOW,
    )

    proposed_only = [
        h for h in list_by_status("proposed") if h.research_domain == marker_domain
    ]
    assert [h.hypothesis_id for h in proposed_only] == [proposed_id]

    accepted_only = [
        h for h in list_by_status("accepted") if h.research_domain == marker_domain
    ]
    assert [h.hypothesis_id for h in accepted_only] == [accepted_id]


def test_list_by_related_asset_matches() -> None:
    asset = f"ASSET-{uuid4().hex[:8]}"
    hypothesis_id = _hypothesis_id()
    insert_hypothesis(
        hypothesis_id=hypothesis_id,
        title="t",
        description="d",
        research_domain="cross_asset_relationships",
        origin="manual_research",
        related_assets=(asset, "OTHERASSET"),
        related_relationships=(),
        created_at=_NOW,
    )
    found = list_by_related_asset(asset)
    assert [h.hypothesis_id for h in found] == [hypothesis_id]


def test_list_by_relationship_matches() -> None:
    relationship_id = f"REL-{uuid4().hex[:8]}"
    hypothesis_id = _hypothesis_id()
    insert_hypothesis(
        hypothesis_id=hypothesis_id,
        title="t",
        description="d",
        research_domain="cross_asset_relationships",
        origin="manual_research",
        related_assets=(),
        related_relationships=(relationship_id,),
        created_at=_NOW,
    )
    found = list_by_relationship(relationship_id)
    assert [h.hypothesis_id for h in found] == [hypothesis_id]


def test_list_by_priority_orders_descending_and_treats_unassigned_as_zero() -> None:
    marker_domain = f"priority-marker-{uuid4().hex[:8]}"
    low_id = _hypothesis_id()
    insert_hypothesis(
        hypothesis_id=low_id,
        title="t",
        description="d",
        research_domain=marker_domain,
        origin="manual_research",
        related_assets=(),
        related_relationships=(),
        created_at=_NOW,
    )
    record_event(
        hypothesis_id=low_id,
        kind="PRIORITY_ASSIGNED",
        payload={"priority_score": "5"},
        recorded_at=_NOW,
    )
    high_id = _hypothesis_id()
    insert_hypothesis(
        hypothesis_id=high_id,
        title="t",
        description="d",
        research_domain=marker_domain,
        origin="manual_research",
        related_assets=(),
        related_relationships=(),
        created_at=_NOW,
    )
    record_event(
        hypothesis_id=high_id,
        kind="PRIORITY_ASSIGNED",
        payload={"priority_score": "50"},
        recorded_at=_NOW,
    )
    unassigned_id = _hypothesis_id()
    insert_hypothesis(
        hypothesis_id=unassigned_id,
        title="t",
        description="d",
        research_domain=marker_domain,
        origin="manual_research",
        related_assets=(),
        related_relationships=(),
        created_at=_NOW,
    )

    ordered = [h.hypothesis_id for h in list_by_priority(research_domain=marker_domain)]
    assert ordered == [high_id, low_id, unassigned_id]
