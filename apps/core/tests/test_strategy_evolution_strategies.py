"""`strategy_evolution.strategies` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.strategy_evolution.strategies import create_strategy

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"se-strat-test-{uuid4().hex[:12]}"


def test_create_strategy_always_reaches_candidate_status() -> None:
    strategy = create_strategy(
        name="test", version="1.0", created_at=_NOW, strategy_id=_id()
    )
    assert strategy.status == "candidate"


def test_create_strategy_generates_id_when_not_supplied() -> None:
    strategy = create_strategy(name="test", version="1.0", created_at=_NOW)
    assert strategy.strategy_id


def test_create_strategy_stores_related_fields() -> None:
    strategy = create_strategy(
        name="test",
        version="1.0",
        created_at=_NOW,
        source_hypothesis="hyp-1",
        source_relationship="rel-1",
        experiment_id="exp-1",
        strategy_id=_id(),
        notes="registered via smoke path",
    )
    assert strategy.source_hypothesis == "hyp-1"
    assert strategy.source_relationship == "rel-1"
    assert strategy.experiment_id == "exp-1"
    assert strategy.notes == "registered via smoke path"


def test_create_strategy_starts_with_no_evidence() -> None:
    strategy = create_strategy(
        name="test", version="1.0", created_at=_NOW, strategy_id=_id()
    )
    assert strategy.evidence_references == ()


def test_create_strategy_with_valid_parent_succeeds() -> None:
    parent = create_strategy(name="parent", version="1.0", created_at=_NOW)
    child = create_strategy(
        name="child",
        version="2.0",
        created_at=_NOW,
        parent_strategy_id=parent.strategy_id,
    )
    assert child.parent_strategy_id == parent.strategy_id


def test_create_strategy_rejects_missing_parent() -> None:
    with pytest.raises(LookupError):
        create_strategy(
            name="child",
            version="2.0",
            created_at=_NOW,
            parent_strategy_id="does-not-exist",
        )


def test_create_strategy_accepts_no_parent() -> None:
    strategy = create_strategy(
        name="root", version="1.0", created_at=_NOW, strategy_id=_id()
    )
    assert strategy.parent_strategy_id is None
