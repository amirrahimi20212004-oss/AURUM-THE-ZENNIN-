"""`strategy_evolution.evidence` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.strategy_evolution.evidence import EvidenceReference, attach_evidence
from aurum_core.strategy_evolution.lifecycle import LifecycleError
from aurum_core.strategy_evolution.monitoring import archive_strategy
from aurum_core.strategy_evolution.strategies import create_strategy

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"se-evi-test-{uuid4().hex[:12]}"


def _strategy_id() -> str:
    return create_strategy(
        name="test", version="1.0", created_at=_NOW, strategy_id=_id()
    ).strategy_id


def test_attach_evidence_appends_references() -> None:
    strategy_id = _strategy_id()
    updated = attach_evidence(
        strategy_id=strategy_id,
        references=(
            EvidenceReference(kind="relationship_discovery", reference_id="rd-1"),
            EvidenceReference(
                kind="research_registry", reference_id="rr-1", description="seed"
            ),
        ),
        at=_NOW,
    )
    assert len(updated.evidence_references) == 2
    assert updated.evidence_references[0].kind == "relationship_discovery"
    assert updated.evidence_references[1].description == "seed"


def test_attach_evidence_accepts_unknown_kind() -> None:
    strategy_id = _strategy_id()
    updated = attach_evidence(
        strategy_id=strategy_id,
        references=(EvidenceReference(kind="a_future_module", reference_id="ref-1"),),
        at=_NOW,
    )
    assert updated.evidence_references[0].kind == "a_future_module"


def test_attach_evidence_rejects_empty_references() -> None:
    strategy_id = _strategy_id()
    with pytest.raises(ValueError, match="non-empty"):
        attach_evidence(strategy_id=strategy_id, references=(), at=_NOW)


def test_attach_evidence_rejects_blank_kind() -> None:
    strategy_id = _strategy_id()
    with pytest.raises(ValueError, match="kind"):
        attach_evidence(
            strategy_id=strategy_id,
            references=(EvidenceReference(kind="  ", reference_id="ref-1"),),
            at=_NOW,
        )


def test_attach_evidence_rejects_blank_reference_id() -> None:
    strategy_id = _strategy_id()
    with pytest.raises(ValueError, match="reference_id"):
        attach_evidence(
            strategy_id=strategy_id,
            references=(EvidenceReference(kind="hypothesis_engine", reference_id=" "),),
            at=_NOW,
        )


def test_attach_evidence_rejects_archived_strategy() -> None:
    strategy_id = _strategy_id()
    archive_strategy(strategy_id=strategy_id, at=_NOW, reason="done")
    with pytest.raises(LifecycleError):
        attach_evidence(
            strategy_id=strategy_id,
            references=(
                EvidenceReference(
                    kind="monte_carlo_scenario_engine", reference_id="mc-1"
                ),
            ),
            at=_NOW,
        )
