"""`relationship_discovery.repository` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.relationship_discovery.events import record_event
from aurum_core.relationship_discovery.repository import (
    DuplicateRelationshipError,
    assemble_relationship,
    insert_relationship,
    list_active_relationships,
    list_by_asset,
    list_by_relationship_type,
    list_weakening_relationships,
)

_NOW = datetime.now(UTC)


def _relationship_id() -> str:
    return f"rd-test-{uuid4().hex[:12]}"


def test_insert_relationship_creates_row_with_no_events_yet() -> None:
    relationship_id = _relationship_id()
    insert_relationship(
        relationship_id=relationship_id,
        asset_a="XAUUSD",
        asset_b="XAGUSD",
        relationship_type="correlation",
        discovered_at=_NOW,
        notes="test note",
    )
    relationship = assemble_relationship(relationship_id)
    assert relationship.status == "candidate"
    assert relationship.validation_count == 0
    assert relationship.failure_count == 0
    assert relationship.strength_score is None
    assert relationship.notes == "test note"


def test_insert_relationship_rejects_duplicate_id() -> None:
    relationship_id = _relationship_id()
    insert_relationship(
        relationship_id=relationship_id,
        asset_a="XAUUSD",
        asset_b="XAGUSD",
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    with pytest.raises(DuplicateRelationshipError):
        insert_relationship(
            relationship_id=relationship_id,
            asset_a="EURUSD",
            asset_b="GBPUSD",
            relationship_type="correlation",
            discovered_at=_NOW,
        )


def test_insert_relationship_rejects_unknown_relationship_type() -> None:
    with pytest.raises(ValueError, match="relationship_type"):
        insert_relationship(
            relationship_id=_relationship_id(),
            asset_a="XAUUSD",
            asset_b="XAGUSD",
            relationship_type="not_a_real_type",  # type: ignore[arg-type]
            discovered_at=_NOW,
        )


def test_insert_relationship_rejects_empty_asset() -> None:
    with pytest.raises(ValueError, match="asset_a and asset_b"):
        insert_relationship(
            relationship_id=_relationship_id(),
            asset_a="",
            asset_b="XAGUSD",
            relationship_type="correlation",
            discovered_at=_NOW,
        )


def test_assemble_relationship_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_relationship(_relationship_id())


def test_status_resolves_from_latest_event() -> None:
    relationship_id = _relationship_id()
    insert_relationship(
        relationship_id=relationship_id,
        asset_a="XAUUSD",
        asset_b="XAGUSD",
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    record_event(
        relationship_id=relationship_id,
        kind="DISCOVERED",
        payload={
            "metric_value": "0.8",
            "sample_size": 40,
            "strength_score": "0.8",
            "stability_score": None,
            "confidence_score": "0.3",
        },
        recorded_at=_NOW,
    )
    relationship = assemble_relationship(relationship_id)
    assert relationship.status == "candidate"
    assert relationship.validation_count == 1
    assert relationship.strength_score == Decimal("0.8")
    assert relationship.confidence_score == Decimal("0.3")
    assert relationship.stability_score is None

    record_event(
        relationship_id=relationship_id,
        kind="VALIDATED",
        payload={
            "metric_value": "0.85",
            "sample_size": 60,
            "strength_score": "0.85",
            "stability_score": "0.9",
            "confidence_score": "0.4",
        },
        recorded_at=_NOW,
    )
    relationship = assemble_relationship(relationship_id)
    assert relationship.status == "validated"
    assert relationship.validation_count == 2
    assert relationship.stability_score == Decimal("0.9")

    record_event(
        relationship_id=relationship_id,
        kind="ACTIVATED",
        payload={"activated_by": "test-user"},
        recorded_at=_NOW,
    )
    assert assemble_relationship(relationship_id).status == "active"

    record_event(
        relationship_id=relationship_id,
        kind="WEAKENED",
        payload={"stability_score": "0.4", "strength_score": "0.7"},
        recorded_at=_NOW,
    )
    relationship = assemble_relationship(relationship_id)
    assert relationship.status == "weakening"
    assert relationship.stability_score == Decimal("0.4")
    assert relationship.strength_score == Decimal("0.7")

    record_event(
        relationship_id=relationship_id,
        kind="DECAYED",
        payload={"stability_score": "0.1", "strength_score": "0.5"},
        recorded_at=_NOW,
    )
    assert assemble_relationship(relationship_id).status == "decayed"

    record_event(
        relationship_id=relationship_id,
        kind="RETIRED",
        payload={"reason": "test done"},
        recorded_at=_NOW,
    )
    assert assemble_relationship(relationship_id).status == "retired"


def test_validation_failed_increments_failure_count_without_status_change() -> None:
    relationship_id = _relationship_id()
    insert_relationship(
        relationship_id=relationship_id,
        asset_a="XAUUSD",
        asset_b="XAGUSD",
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    record_event(
        relationship_id=relationship_id,
        kind="DISCOVERED",
        payload={
            "metric_value": "0.8",
            "sample_size": 40,
            "strength_score": "0.8",
            "stability_score": None,
            "confidence_score": "0.3",
        },
        recorded_at=_NOW,
    )
    record_event(
        relationship_id=relationship_id,
        kind="VALIDATION_FAILED",
        payload={"metric_value": "0.2", "sample_size": 40, "reasons": ["too weak"]},
        recorded_at=_NOW,
    )
    relationship = assemble_relationship(relationship_id)
    assert relationship.status == "candidate"
    assert relationship.failure_count == 1
    assert relationship.validation_count == 1


def test_list_by_asset_matches_either_side() -> None:
    relationship_id = _relationship_id()
    asset = f"ASSET-{uuid4().hex[:8]}"
    insert_relationship(
        relationship_id=relationship_id,
        asset_a=asset,
        asset_b="XAGUSD",
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    other_id = _relationship_id()
    insert_relationship(
        relationship_id=other_id,
        asset_a="EURUSD",
        asset_b=asset,
        relationship_type="spread",
        discovered_at=_NOW,
    )
    found_ids = {r.relationship_id for r in list_by_asset(asset)}
    assert found_ids == {relationship_id, other_id}


def test_list_by_relationship_type_filters() -> None:
    relationship_id = _relationship_id()
    marker = f"TYPE-MARKER-{uuid4().hex[:8]}"
    insert_relationship(
        relationship_id=relationship_id,
        asset_a=marker,
        asset_b="XAGUSD",
        relationship_type="distance",
        discovered_at=_NOW,
    )
    mine = [r for r in list_by_relationship_type("distance") if r.asset_a == marker]
    assert [r.relationship_id for r in mine] == [relationship_id]


def test_list_active_relationships_only_returns_active_status() -> None:
    marker = f"ACTIVE-MARKER-{uuid4().hex[:8]}"
    active_id = _relationship_id()
    insert_relationship(
        relationship_id=active_id,
        asset_a=marker,
        asset_b="XAGUSD",
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    record_event(
        relationship_id=active_id,
        kind="DISCOVERED",
        payload={
            "metric_value": "0.8",
            "sample_size": 40,
            "strength_score": "0.8",
            "stability_score": None,
            "confidence_score": "0.3",
        },
        recorded_at=_NOW,
    )
    record_event(
        relationship_id=active_id,
        kind="VALIDATED",
        payload={
            "metric_value": "0.8",
            "sample_size": 40,
            "strength_score": "0.8",
            "stability_score": "0.9",
            "confidence_score": "0.3",
        },
        recorded_at=_NOW,
    )
    record_event(
        relationship_id=active_id,
        kind="ACTIVATED",
        payload={"activated_by": "test-user"},
        recorded_at=_NOW,
    )

    candidate_id = _relationship_id()
    insert_relationship(
        relationship_id=candidate_id,
        asset_a=marker,
        asset_b="EURUSD",
        relationship_type="correlation",
        discovered_at=_NOW,
    )

    mine = [r for r in list_active_relationships() if r.asset_a == marker]
    assert [r.relationship_id for r in mine] == [active_id]


def test_list_weakening_relationships_only_returns_weakening_status() -> None:
    marker = f"WEAK-MARKER-{uuid4().hex[:8]}"
    weakening_id = _relationship_id()
    insert_relationship(
        relationship_id=weakening_id,
        asset_a=marker,
        asset_b="XAGUSD",
        relationship_type="correlation",
        discovered_at=_NOW,
    )
    for kind, payload in (
        (
            "DISCOVERED",
            {
                "metric_value": "0.8",
                "sample_size": 40,
                "strength_score": "0.8",
                "stability_score": None,
                "confidence_score": "0.3",
            },
        ),
        (
            "VALIDATED",
            {
                "metric_value": "0.8",
                "sample_size": 40,
                "strength_score": "0.8",
                "stability_score": "0.9",
                "confidence_score": "0.3",
            },
        ),
        ("ACTIVATED", {"activated_by": "test-user"}),
        ("WEAKENED", {"stability_score": "0.4", "strength_score": "0.7"}),
    ):
        record_event(
            relationship_id=weakening_id, kind=kind, payload=payload, recorded_at=_NOW  # type: ignore[arg-type]
        )

    mine = [r for r in list_weakening_relationships() if r.asset_a == marker]
    assert [r.relationship_id for r in mine] == [weakening_id]
