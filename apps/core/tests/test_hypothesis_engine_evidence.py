"""`hypothesis_engine.evidence` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.hypothesis_engine.evidence import EvidenceReference, associate_evidence
from aurum_core.hypothesis_engine.hypotheses import create_hypothesis
from aurum_core.hypothesis_engine.lifecycle import LifecycleError
from aurum_core.hypothesis_engine.monitoring import archive_hypothesis

_NOW = datetime.now(UTC)


def _create() -> str:
    hypothesis = create_hypothesis(
        title="test hypothesis",
        description="a test hypothesis for evidence association",
        research_domain="cross_asset_relationships",
        origin="manual_research",
        created_at=_NOW,
        hypothesis_id=f"he-evid-test-{uuid4().hex[:12]}",
    )
    return hypothesis.hypothesis_id


def test_associate_evidence_appends_references() -> None:
    hypothesis_id = _create()
    updated = associate_evidence(
        hypothesis_id=hypothesis_id,
        references=(
            EvidenceReference(kind="relationship", reference_id="rel-1"),
            EvidenceReference(
                kind="statistical_metric",
                reference_id="pearson-0.8",
                description="strong",
            ),
        ),
        at=_NOW,
    )
    assert len(updated.evidence_references) == 2
    assert updated.evidence_references[0].kind == "relationship"
    assert updated.evidence_references[0].reference_id == "rel-1"
    assert updated.evidence_references[1].description == "strong"


def test_associate_evidence_accumulates_across_multiple_calls() -> None:
    hypothesis_id = _create()
    associate_evidence(
        hypothesis_id=hypothesis_id,
        references=(EvidenceReference(kind="relationship", reference_id="rel-1"),),
        at=_NOW,
    )
    updated = associate_evidence(
        hypothesis_id=hypothesis_id,
        references=(EvidenceReference(kind="research_note", reference_id="note-1"),),
        at=_NOW,
    )
    assert [r.reference_id for r in updated.evidence_references] == ["rel-1", "note-1"]


def test_associate_evidence_rejects_empty_references() -> None:
    hypothesis_id = _create()
    with pytest.raises(ValueError, match="non-empty"):
        associate_evidence(hypothesis_id=hypothesis_id, references=(), at=_NOW)


def test_associate_evidence_rejects_unknown_kind() -> None:
    hypothesis_id = _create()
    with pytest.raises(ValueError, match="unknown evidence kind"):
        associate_evidence(
            hypothesis_id=hypothesis_id,
            references=(
                EvidenceReference(kind="not_a_real_kind", reference_id="x"),  # type: ignore[arg-type]
            ),
            at=_NOW,
        )


def test_associate_evidence_rejects_empty_reference_id() -> None:
    hypothesis_id = _create()
    with pytest.raises(ValueError, match="reference_id"):
        associate_evidence(
            hypothesis_id=hypothesis_id,
            references=(EvidenceReference(kind="relationship", reference_id=""),),
            at=_NOW,
        )


def test_associate_evidence_raises_when_archived() -> None:
    hypothesis_id = _create()
    archive_hypothesis(hypothesis_id=hypothesis_id, reason="test", at=_NOW)
    with pytest.raises(LifecycleError):
        associate_evidence(
            hypothesis_id=hypothesis_id,
            references=(EvidenceReference(kind="relationship", reference_id="rel-1"),),
            at=_NOW,
        )
