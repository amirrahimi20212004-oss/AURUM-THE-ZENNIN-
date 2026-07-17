"""`monte_carlo_scenario_engine.scenarios` tests. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.monte_carlo_scenario_engine.lifecycle import LifecycleError
from aurum_core.monte_carlo_scenario_engine.scenarios import (
    archive_scenario,
    register_scenario,
    update_scenario,
)

_NOW = datetime.now(UTC)


def _scenario_id() -> str:
    return f"mcse-scen-test-{uuid4().hex[:12]}"


def test_register_scenario_always_registers() -> None:
    scenario = register_scenario(
        name="2008 Crash Replay",
        description="Historical replay of the 2008 crisis",
        scenario_type="historical_scenario_replay",
        created_at=_NOW,
        scenario_id=_scenario_id(),
        parameters={"start_date": "2008-09-01"},
    )
    assert scenario.status == "active"
    assert scenario.name == "2008 Crash Replay"
    assert scenario.parameters == {"start_date": "2008-09-01"}


def test_register_scenario_generates_id_when_none_supplied() -> None:
    scenario = register_scenario(
        name="a",
        description="d",
        scenario_type="monte_carlo",
        created_at=_NOW,
    )
    assert scenario.scenario_id  # non-empty, auto-generated


def test_register_scenario_defaults_parameters_to_empty() -> None:
    scenario = register_scenario(
        name="a", description="d", scenario_type="monte_carlo", created_at=_NOW
    )
    assert scenario.parameters == {}


def test_update_scenario_replaces_parameters_entirely() -> None:
    scenario = register_scenario(
        name="a",
        description="d",
        scenario_type="monte_carlo",
        created_at=_NOW,
        parameters={"a": "1", "b": "2"},
        scenario_id=_scenario_id(),
    )
    updated = update_scenario(
        scenario_id=scenario.scenario_id, at=_NOW, parameters={"c": "3"}
    )
    assert updated.parameters == {"c": "3"}
    assert updated.status == "active"


def test_update_scenario_raises_when_archived() -> None:
    scenario = register_scenario(
        name="a",
        description="d",
        scenario_type="monte_carlo",
        created_at=_NOW,
        scenario_id=_scenario_id(),
    )
    archive_scenario(scenario_id=scenario.scenario_id, at=_NOW, reason="done")
    with pytest.raises(LifecycleError):
        update_scenario(
            scenario_id=scenario.scenario_id, at=_NOW, parameters={"x": "1"}
        )


def test_archive_scenario_success() -> None:
    scenario = register_scenario(
        name="a",
        description="d",
        scenario_type="monte_carlo",
        created_at=_NOW,
        scenario_id=_scenario_id(),
    )
    archived = archive_scenario(
        scenario_id=scenario.scenario_id, at=_NOW, reason="no longer needed"
    )
    assert archived.status == "archived"


def test_archive_scenario_raises_when_already_archived() -> None:
    scenario = register_scenario(
        name="a",
        description="d",
        scenario_type="monte_carlo",
        created_at=_NOW,
        scenario_id=_scenario_id(),
    )
    archive_scenario(scenario_id=scenario.scenario_id, at=_NOW, reason="first")
    with pytest.raises(LifecycleError):
        archive_scenario(scenario_id=scenario.scenario_id, at=_NOW, reason="second")
