"""`research_registry.evidence` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.research_registry.evidence import EvidenceReference, attach_evidence
from aurum_core.research_registry.experiments import create_experiment
from aurum_core.research_registry.lifecycle import LifecycleError
from aurum_core.research_registry.monitoring import archive_experiment

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"rr-evi-test-{uuid4().hex[:12]}"


def _experiment_id() -> str:
    return create_experiment(
        experiment_name="test",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
        experiment_id=_id(),
    ).experiment_id


def test_attach_evidence_appends_references() -> None:
    experiment_id = _experiment_id()
    updated = attach_evidence(
        experiment_id=experiment_id,
        references=(
            EvidenceReference(kind="relationship_discovery", reference_id="rd-1"),
            EvidenceReference(
                kind="market_universe", reference_id="mu-1", description="seed"
            ),
        ),
        at=_NOW,
    )
    assert len(updated.evidence_references) == 2
    assert updated.evidence_references[0].kind == "relationship_discovery"
    assert updated.evidence_references[1].description == "seed"


def test_attach_evidence_accepts_unknown_kind() -> None:
    experiment_id = _experiment_id()
    updated = attach_evidence(
        experiment_id=experiment_id,
        references=(EvidenceReference(kind="a_future_module", reference_id="ref-1"),),
        at=_NOW,
    )
    assert updated.evidence_references[0].kind == "a_future_module"


def test_attach_evidence_rejects_empty_references() -> None:
    experiment_id = _experiment_id()
    with pytest.raises(ValueError, match="non-empty"):
        attach_evidence(experiment_id=experiment_id, references=(), at=_NOW)


def test_attach_evidence_rejects_blank_kind() -> None:
    experiment_id = _experiment_id()
    with pytest.raises(ValueError, match="kind"):
        attach_evidence(
            experiment_id=experiment_id,
            references=(EvidenceReference(kind="  ", reference_id="ref-1"),),
            at=_NOW,
        )


def test_attach_evidence_rejects_blank_reference_id() -> None:
    experiment_id = _experiment_id()
    with pytest.raises(ValueError, match="reference_id"):
        attach_evidence(
            experiment_id=experiment_id,
            references=(EvidenceReference(kind="hypothesis_engine", reference_id=" "),),
            at=_NOW,
        )


def test_attach_evidence_rejects_archived_experiment() -> None:
    experiment_id = _experiment_id()
    archive_experiment(experiment_id=experiment_id, at=_NOW, reason="done")
    with pytest.raises(LifecycleError):
        attach_evidence(
            experiment_id=experiment_id,
            references=(
                EvidenceReference(
                    kind="monte_carlo_scenario_engine", reference_id="mc-1"
                ),
            ),
            at=_NOW,
        )
