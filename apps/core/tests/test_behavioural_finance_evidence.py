"""`behavioural_finance.evidence` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.behavioural_finance.evidence import (
    EvidenceReference,
    associate_evidence,
)
from aurum_core.behavioural_finance.lifecycle import LifecycleError
from aurum_core.behavioural_finance.monitoring import (
    accept_observation,
    archive_observation,
    review_observation,
)
from aurum_core.behavioural_finance.observations import register_observation

_NOW = datetime.now(UTC)


def _observation_id() -> str:
    return f"bfe-evi-test-{uuid4().hex[:12]}"


def _register() -> str:
    observation = register_observation(
        observation_type="disposition_effect",
        description="d",
        observed_at=_NOW,
        observation_id=_observation_id(),
    )
    return observation.observation_id


def test_associate_evidence_appends_references() -> None:
    observation_id = _register()
    updated = associate_evidence(
        observation_id=observation_id,
        references=(
            EvidenceReference(kind="market_observation", reference_id="mkt-1"),
            EvidenceReference(
                kind="validation_record",
                reference_id="val-1",
                description="strong grade",
            ),
        ),
        at=_NOW,
    )
    assert len(updated.evidence_references) == 2
    assert updated.evidence_references[0].kind == "market_observation"
    assert updated.evidence_references[1].description == "strong grade"


def test_associate_evidence_rejects_empty_references() -> None:
    observation_id = _register()
    with pytest.raises(ValueError, match="non-empty"):
        associate_evidence(observation_id=observation_id, references=(), at=_NOW)


def test_associate_evidence_rejects_blank_reference_id() -> None:
    observation_id = _register()
    with pytest.raises(ValueError, match="reference_id"):
        associate_evidence(
            observation_id=observation_id,
            references=(EvidenceReference(kind="research_note", reference_id="  "),),
            at=_NOW,
        )


def test_associate_evidence_legal_before_archived() -> None:
    observation_id = _register()
    review_observation(observation_id=observation_id, at=_NOW)
    accept_observation(observation_id=observation_id, at=_NOW, accepted_by="tester")
    updated = associate_evidence(
        observation_id=observation_id,
        references=(EvidenceReference(kind="relationship", reference_id="rel-1"),),
        at=_NOW,
    )
    assert updated.status == "accepted"
    assert len(updated.evidence_references) == 1


def test_associate_evidence_rejects_archived_observation() -> None:
    observation_id = _register()
    archive_observation(observation_id=observation_id, at=_NOW, reason="shelved")
    with pytest.raises(LifecycleError):
        associate_evidence(
            observation_id=observation_id,
            references=(
                EvidenceReference(kind="knowledge_graph_entity", reference_id="kg-1"),
            ),
            at=_NOW,
        )
