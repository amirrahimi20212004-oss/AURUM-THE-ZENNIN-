"""`relationship_discovery.discovery` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from aurum_core.relationship_discovery.discovery import discover_relationship
from aurum_core.relationship_discovery.repository import get_relationship_row
from aurum_core.relationship_discovery.validation import ValidationParameters

_NOW = datetime.now(UTC)


def _relationship_id() -> str:
    return f"rd-disc-test-{uuid4().hex[:12]}"


def test_discover_relationship_registers_when_validation_passes() -> None:
    relationship_id = _relationship_id()
    outcome = discover_relationship(
        relationship_id=relationship_id,
        asset_a="XAUUSD",
        asset_b="XAGUSD",
        relationship_type="correlation",
        metric_value=Decimal("0.85"),
        sample_size=50,
        discovered_at=_NOW,
        stability_history=(Decimal("0.8"), Decimal("0.82"), Decimal("0.85")),
        notes="strong precious-metals correlation",
    )
    assert outcome.registered
    assert outcome.validation.passed
    relationship = outcome.relationship
    assert relationship is not None
    assert relationship.relationship_id == relationship_id
    assert relationship.status == "candidate"
    assert relationship.validation_count == 1
    assert relationship.failure_count == 0
    assert relationship.strength_score == Decimal("0.85")
    assert relationship.stability_score is not None
    assert relationship.notes == "strong precious-metals correlation"


def test_discover_relationship_refuses_when_validation_fails() -> None:
    relationship_id = _relationship_id()
    outcome = discover_relationship(
        relationship_id=relationship_id,
        asset_a="AAA",
        asset_b="BBB",
        relationship_type="correlation",
        metric_value=Decimal("0.1"),
        sample_size=50,
        discovered_at=_NOW,
    )
    assert not outcome.registered
    assert not outcome.validation.passed
    assert outcome.relationship is None
    # Nothing was persisted -- the structural refusal is a fact about
    # the database, not just the returned outcome.
    assert get_relationship_row(relationship_id) is None


def test_discover_relationship_refuses_on_insufficient_sample_size() -> None:
    relationship_id = _relationship_id()
    outcome = discover_relationship(
        relationship_id=relationship_id,
        asset_a="AAA",
        asset_b="BBB",
        relationship_type="correlation",
        metric_value=Decimal("0.9"),
        sample_size=5,
        discovered_at=_NOW,
    )
    assert not outcome.registered
    assert get_relationship_row(relationship_id) is None


def test_discover_relationship_generates_id_when_none_supplied() -> None:
    outcome = discover_relationship(
        asset_a="XAUUSD",
        asset_b="XPTUSD",
        relationship_type="correlation",
        metric_value=Decimal("0.9"),
        sample_size=50,
        discovered_at=_NOW,
    )
    assert outcome.registered
    assert outcome.relationship is not None
    assert outcome.relationship.relationship_id  # non-empty, auto-generated


def test_discover_relationship_respects_custom_validation_params() -> None:
    relationship_id = _relationship_id()
    strict_params = ValidationParameters(
        min_sample_size=100, min_strength_threshold=Decimal("0.95")
    )
    outcome = discover_relationship(
        relationship_id=relationship_id,
        asset_a="XAUUSD",
        asset_b="XAGUSD",
        relationship_type="correlation",
        metric_value=Decimal("0.85"),
        sample_size=50,
        discovered_at=_NOW,
        validation_params=strict_params,
    )
    assert not outcome.registered
    assert len(outcome.validation.reasons) == 2
