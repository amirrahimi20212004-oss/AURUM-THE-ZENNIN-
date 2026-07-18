"""`strategy_evolution.revisions` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.strategy_evolution.lifecycle import LifecycleError
from aurum_core.strategy_evolution.monitoring import archive_strategy
from aurum_core.strategy_evolution.repository import Strategy, assemble_strategy
from aurum_core.strategy_evolution.revisions import create_revision
from aurum_core.strategy_evolution.strategies import create_strategy

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"se-rev-test-{uuid4().hex[:12]}"


def _create() -> Strategy:
    return create_strategy(
        name="test", version="1.0", created_at=_NOW, strategy_id=_id()
    )


def test_first_revision_advances_status_to_draft() -> None:
    strategy = _create()
    revision = create_revision(
        strategy_id=strategy.strategy_id, reason="initial parameters", at=_NOW
    )
    assert revision.revision_number == 1
    updated = assemble_strategy(strategy.strategy_id)
    assert updated.status == "draft"


def test_second_revision_does_not_change_status() -> None:
    strategy = _create()
    create_revision(strategy_id=strategy.strategy_id, reason="first", at=_NOW)
    second = create_revision(strategy_id=strategy.strategy_id, reason="second", at=_NOW)
    assert second.revision_number == 2
    updated = assemble_strategy(strategy.strategy_id)
    assert updated.status == "draft"  # unchanged by the second revision


def test_revision_number_is_never_caller_supplied() -> None:
    """`create_revision` accepts no `revision_number` parameter at all
    -- it is always module-computed (ADR-0036 Context)."""
    strategy = _create()
    revision = create_revision(strategy_id=strategy.strategy_id, reason="x", at=_NOW)
    assert revision.revision_number == 1


def test_create_revision_stores_reason_and_references() -> None:
    strategy = _create()
    revision = create_revision(
        strategy_id=strategy.strategy_id,
        reason="tuning entry threshold",
        at=_NOW,
        parameter_reference="param-1",
        dataset_reference="ds-1",
    )
    assert revision.reason == "tuning entry threshold"
    assert revision.parameter_reference == "param-1"
    assert revision.dataset_reference == "ds-1"


def test_create_revision_rejects_archived_strategy() -> None:
    strategy = _create()
    archive_strategy(strategy_id=strategy.strategy_id, at=_NOW, reason="shelved")
    with pytest.raises(LifecycleError):
        create_revision(strategy_id=strategy.strategy_id, reason="too late", at=_NOW)


def test_create_revision_generates_id_when_not_supplied() -> None:
    strategy = _create()
    revision = create_revision(strategy_id=strategy.strategy_id, reason="x", at=_NOW)
    assert revision.revision_id
