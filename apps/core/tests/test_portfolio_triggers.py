"""`portfolio.triggers` tests. Requires a real Postgres with migrations
applied (records to `portfolio_events`).
"""

from datetime import UTC, datetime

import pytest

from aurum_core.portfolio.triggers import (
    ALL_ALLOCATION_TRIGGERS,
    InvalidAllocationTriggerError,
    fire_trigger,
)


def test_all_four_triggers_are_registered() -> None:
    assert {
        "MANUAL",
        "NEW_STRATEGY_REGISTERED",
        "STRATEGY_RETIRED",
        "SCHEDULED_REVIEW",
    } == ALL_ALLOCATION_TRIGGERS


def test_fire_trigger_records_firing() -> None:
    firing = fire_trigger(
        trigger="MANUAL",
        fired_by="test-suite",
        fired_at=datetime.now(UTC),
        reason="test",
    )
    assert firing.trigger == "MANUAL"
    assert firing.fired_by == "test-suite"
    assert firing.reason == "test"


def test_fire_trigger_rejects_invalid_trigger() -> None:
    with pytest.raises(InvalidAllocationTriggerError):
        fire_trigger(
            trigger="NOT_A_REAL_TRIGGER",  # type: ignore[arg-type]
            fired_by="test-suite",
            fired_at=datetime.now(UTC),
        )


def test_fire_trigger_requires_nonempty_fired_by() -> None:
    with pytest.raises(ValueError, match="fired_by"):
        fire_trigger(trigger="MANUAL", fired_by="  ", fired_at=datetime.now(UTC))
