"""`hypothesis_engine.hypotheses` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.hypothesis_engine.hypotheses import assign_priority, create_hypothesis
from aurum_core.hypothesis_engine.lifecycle import LifecycleError
from aurum_core.hypothesis_engine.monitoring import archive_hypothesis

_NOW = datetime.now(UTC)


def _hypothesis_id() -> str:
    return f"he-hyp-test-{uuid4().hex[:12]}"


def test_create_hypothesis_always_registers() -> None:
    hypothesis = create_hypothesis(
        title="a testable hypothesis",
        description="description of the hypothesis",
        research_domain="cross_asset_relationships",
        origin="relationship_discovery",
        related_assets=("XAUUSD", "XAGUSD"),
        related_relationships=("rel-1",),
        confidence_score=Decimal("0.7"),
        notes="test note",
        created_at=_NOW,
        hypothesis_id=_hypothesis_id(),
    )
    assert hypothesis.status == "proposed"
    assert hypothesis.confidence_score == Decimal("0.7")
    assert hypothesis.related_assets == ("XAUUSD", "XAGUSD")
    assert hypothesis.related_relationships == ("rel-1",)
    assert hypothesis.notes == "test note"
    assert hypothesis.validation_count == 0
    assert hypothesis.failure_count == 0


def test_create_hypothesis_generates_id_when_none_supplied() -> None:
    hypothesis = create_hypothesis(
        title="t",
        description="d",
        research_domain="cross_asset_relationships",
        origin="manual_research",
        created_at=_NOW,
    )
    assert hypothesis.hypothesis_id  # non-empty, auto-generated


def test_create_hypothesis_defaults_related_fields_to_empty() -> None:
    hypothesis = create_hypothesis(
        title="t",
        description="d",
        research_domain="cross_asset_relationships",
        origin="manual_research",
        created_at=_NOW,
    )
    assert hypothesis.related_assets == ()
    assert hypothesis.related_relationships == ()
    assert hypothesis.confidence_score is None


def test_assign_priority_computes_and_records_score() -> None:
    hypothesis_id = _hypothesis_id()
    create_hypothesis(
        title="t",
        description="d",
        research_domain="cross_asset_relationships",
        origin="manual_research",
        created_at=_NOW,
        hypothesis_id=hypothesis_id,
    )
    updated = assign_priority(
        hypothesis_id=hypothesis_id,
        at=_NOW + timedelta(days=2),
        manual_priority=Decimal("10"),
        evidence_strength=Decimal("0.8"),
        relationship_confidence=Decimal("0.5"),
    )
    assert updated.priority_score is not None
    assert updated.priority_score > Decimal("0")


def test_assign_priority_derives_freshness_from_created_at() -> None:
    hypothesis_id = _hypothesis_id()
    create_hypothesis(
        title="t",
        description="d",
        research_domain="cross_asset_relationships",
        origin="manual_research",
        created_at=_NOW,
        hypothesis_id=hypothesis_id,
    )
    fresh = assign_priority(
        hypothesis_id=hypothesis_id, at=_NOW, manual_priority=Decimal("0")
    )
    stale = assign_priority(
        hypothesis_id=hypothesis_id,
        at=_NOW + timedelta(days=100),
        manual_priority=Decimal("0"),
    )
    assert fresh.priority_score is not None
    assert stale.priority_score is not None
    assert stale.priority_score > fresh.priority_score


def test_assign_priority_reflects_supporting_observation_count() -> None:
    from aurum_core.hypothesis_engine.evidence import (
        EvidenceReference,
        associate_evidence,
    )

    hypothesis_id = _hypothesis_id()
    create_hypothesis(
        title="t",
        description="d",
        research_domain="cross_asset_relationships",
        origin="manual_research",
        created_at=_NOW,
        hypothesis_id=hypothesis_id,
    )
    before = assign_priority(
        hypothesis_id=hypothesis_id, at=_NOW, manual_priority=Decimal("0")
    )
    associate_evidence(
        hypothesis_id=hypothesis_id,
        references=(EvidenceReference(kind="relationship", reference_id="rel-1"),),
        at=_NOW,
    )
    after = assign_priority(
        hypothesis_id=hypothesis_id, at=_NOW, manual_priority=Decimal("0")
    )
    assert before.priority_score is not None
    assert after.priority_score is not None
    assert after.priority_score > before.priority_score


def test_assign_priority_raises_when_archived() -> None:
    hypothesis_id = _hypothesis_id()
    create_hypothesis(
        title="t",
        description="d",
        research_domain="cross_asset_relationships",
        origin="manual_research",
        created_at=_NOW,
        hypothesis_id=hypothesis_id,
    )
    archive_hypothesis(hypothesis_id=hypothesis_id, reason="test", at=_NOW)
    with pytest.raises(LifecycleError):
        assign_priority(
            hypothesis_id=hypothesis_id, at=_NOW, manual_priority=Decimal("10")
        )
