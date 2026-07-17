"""`validation_evidence_engine.validation` tests. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

from aurum_core.validation_evidence_engine.validation import create_validation

_NOW = datetime.now(UTC)


def _validation_id() -> str:
    return f"vee-val-test-{uuid4().hex[:12]}"


def test_create_validation_always_registers() -> None:
    validation = create_validation(
        related_hypothesis_id="hyp-1",
        validation_type="statistical",
        created_at=_NOW,
        notes="test note",
        validation_id=_validation_id(),
    )
    assert validation.status == "pending"
    assert validation.related_hypothesis_id == "hyp-1"
    assert validation.validation_type == "statistical"
    assert validation.notes == "test note"
    assert validation.evidence_grade is None


def test_create_validation_generates_id_when_none_supplied() -> None:
    validation = create_validation(
        related_hypothesis_id="hyp-1",
        validation_type="robustness",
        created_at=_NOW,
    )
    assert validation.validation_id  # non-empty, auto-generated


def test_create_validation_defaults_notes_to_none() -> None:
    validation = create_validation(
        related_hypothesis_id="hyp-1",
        validation_type="cross_validation",
        created_at=_NOW,
    )
    assert validation.notes is None
