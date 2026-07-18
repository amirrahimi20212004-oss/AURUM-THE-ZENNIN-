"""`decision_engine.evidence` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.decision_engine.decisions import create_decision
from aurum_core.decision_engine.evidence import attach_evidence
from aurum_core.decision_engine.lifecycle import LifecycleError
from aurum_core.decision_engine.monitoring import archive_decision, begin_evaluation

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"de-evi-test-{uuid4().hex[:12]}"


def _created_decision_id() -> str:
    return create_decision(
        decision_name="test",
        decision_type="x",
        priority=1,
        overall_confidence=Decimal("0.5"),
        evidence_grade="grade_b",
        created_at=_NOW,
        decision_id=_id(),
    ).decision_id


def _evaluating_decision_id() -> str:
    decision_id = _created_decision_id()
    begin_evaluation(decision_id=decision_id, at=_NOW)
    return decision_id


def test_attach_evidence_starts_attached() -> None:
    decision_id = _evaluating_decision_id()
    evidence = attach_evidence(
        decision_id=decision_id,
        source_module="alpha_discovery",
        source_reference="alpha-candidate-1",
        evidence_type="signal_strength",
        weight=Decimal("0.8"),
        created_at=_NOW,
    )
    assert evidence.status == "attached"


def test_attach_evidence_generates_id_when_not_supplied() -> None:
    decision_id = _evaluating_decision_id()
    evidence = attach_evidence(
        decision_id=decision_id,
        source_module="market_universe",
        source_reference="relationship-1",
        evidence_type="correlation",
        weight=Decimal("0.5"),
        created_at=_NOW,
    )
    assert evidence.evidence_id


def test_attach_evidence_stores_fields() -> None:
    decision_id = _evaluating_decision_id()
    evidence = attach_evidence(
        decision_id=decision_id,
        source_module="research_registry",
        source_reference="experiment-1",
        evidence_type="experiment_result",
        weight=Decimal("0.65"),
        created_at=_NOW,
        evidence_id=_id(),
    )
    assert evidence.decision_id == decision_id
    assert evidence.source_module == "research_registry"
    assert evidence.source_reference == "experiment-1"
    assert evidence.evidence_type == "experiment_result"
    assert evidence.weight == Decimal("0.65")


def test_attach_evidence_rejects_missing_decision() -> None:
    with pytest.raises(LookupError):
        attach_evidence(
            decision_id="does-not-exist",
            source_module="alpha_discovery",
            source_reference="ref-1",
            evidence_type="signal_strength",
            weight=Decimal("0.5"),
            created_at=_NOW,
        )


def test_attach_evidence_rejects_created_decision() -> None:
    """A decision still `created` (evaluation not yet begun) is not
    eligible (ADR-0040 Context)."""
    decision_id = _created_decision_id()
    with pytest.raises(LifecycleError):
        attach_evidence(
            decision_id=decision_id,
            source_module="alpha_discovery",
            source_reference="ref-1",
            evidence_type="signal_strength",
            weight=Decimal("0.5"),
            created_at=_NOW,
        )


def test_attach_evidence_rejects_archived_decision() -> None:
    decision_id = _evaluating_decision_id()
    archive_decision(decision_id=decision_id, at=_NOW, reason="closing")
    with pytest.raises(LifecycleError):
        attach_evidence(
            decision_id=decision_id,
            source_module="alpha_discovery",
            source_reference="ref-1",
            evidence_type="signal_strength",
            weight=Decimal("0.5"),
            created_at=_NOW,
        )


def test_attach_evidence_accepts_unknown_source_module() -> None:
    """`source_module` documents eleven known values but never
    validates against them -- unknown values are permitted (ADR-0040
    Context)."""
    decision_id = _evaluating_decision_id()
    evidence = attach_evidence(
        decision_id=decision_id,
        source_module="a_brand_new_future_module",
        source_reference="ref-1",
        evidence_type="x",
        weight=Decimal("0.5"),
        created_at=_NOW,
    )
    assert evidence.source_module == "a_brand_new_future_module"


def test_attach_evidence_accepts_unknown_evidence_type() -> None:
    decision_id = _evaluating_decision_id()
    evidence = attach_evidence(
        decision_id=decision_id,
        source_module="alpha_discovery",
        source_reference="ref-1",
        evidence_type="a_brand_new_evidence_type",
        weight=Decimal("0.5"),
        created_at=_NOW,
    )
    assert evidence.evidence_type == "a_brand_new_evidence_type"
