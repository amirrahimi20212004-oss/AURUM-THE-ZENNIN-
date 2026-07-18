"""`decision_engine.decisions` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from aurum_core.decision_engine.decisions import create_decision

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"de-dec-test-{uuid4().hex[:12]}"


def test_create_decision_always_reaches_created_status() -> None:
    decision = create_decision(
        decision_name="test",
        decision_type="allocation_change",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
        decision_id=_id(),
    )
    assert decision.status == "created"


def test_create_decision_generates_id_when_not_supplied() -> None:
    decision = create_decision(
        decision_name="test",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
    )
    assert decision.decision_id


def test_create_decision_stores_name_and_type() -> None:
    decision = create_decision(
        decision_name="Increase Gold Exposure",
        decision_type="allocation_change",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
        decision_id=_id(),
    )
    assert decision.decision_name == "Increase Gold Exposure"
    assert decision.decision_type == "allocation_change"


def test_create_decision_stores_priority_confidence_and_grade() -> None:
    decision = create_decision(
        decision_name="test",
        decision_type="x",
        priority=7,
        overall_confidence=Decimal("0.92"),
        evidence_grade="grade_a",
        created_at=_NOW,
        decision_id=_id(),
    )
    assert decision.priority == 7
    assert decision.overall_confidence == Decimal("0.92")
    assert decision.evidence_grade == "grade_a"


def test_create_decision_stores_notes() -> None:
    decision = create_decision(
        decision_name="test",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
        decision_id=_id(),
        notes="registered via smoke path",
    )
    assert decision.notes == "registered via smoke path"


def test_create_decision_defaults_to_no_notes() -> None:
    decision = create_decision(
        decision_name="test",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
        decision_id=_id(),
    )
    assert decision.notes is None


def test_create_decision_accepts_unknown_decision_type() -> None:
    """`decision_type` is a deliberately open string -- unknown values
    are permitted (ADR-0040 Context)."""
    decision = create_decision(
        decision_name="test",
        decision_type="a_brand_new_decision_type",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
        decision_id=_id(),
    )
    assert decision.decision_type == "a_brand_new_decision_type"


def test_create_decision_accepts_unknown_evidence_grade() -> None:
    """`evidence_grade` is a deliberately open string -- unknown values
    are permitted (ADR-0040 Context)."""
    decision = create_decision(
        decision_name="test",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="a_brand_new_grade",
        created_at=_NOW,
        decision_id=_id(),
    )
    assert decision.evidence_grade == "a_brand_new_grade"
