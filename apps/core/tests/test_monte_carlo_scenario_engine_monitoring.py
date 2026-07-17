"""`monte_carlo_scenario_engine.monitoring` tests. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.monte_carlo_scenario_engine.lifecycle import LifecycleError
from aurum_core.monte_carlo_scenario_engine.monitoring import (
    archive_simulation,
    calculate_risk_metrics,
    complete_simulation,
    fail_simulation,
    start_simulation,
    summarize_monitoring,
)
from aurum_core.monte_carlo_scenario_engine.repository import Simulation
from aurum_core.monte_carlo_scenario_engine.simulation import create_simulation

_NOW = datetime.now(UTC)
_OUTCOMES = tuple(Decimal(x) for x in range(-50, 950))


def _simulation_id() -> str:
    return f"mcse-mon-test-{uuid4().hex[:12]}"


def _create() -> Simulation:
    return create_simulation(
        related_hypothesis_id="hyp-1",
        simulation_type="monte_carlo",
        num_iterations=1000,
        random_seed=42,
        confidence_level=Decimal("0.95"),
        created_at=_NOW,
        simulation_id=_simulation_id(),
    )


def _create_and_complete() -> Simulation:
    simulation = _create()
    start_simulation(simulation_id=simulation.simulation_id, at=_NOW)
    return complete_simulation(
        simulation_id=simulation.simulation_id,
        at=_NOW,
        outcomes=_OUTCOMES,
        worst_drawdown=Decimal("120.5"),
    )


def test_start_requires_pending_status() -> None:
    simulation = _create_and_complete()  # already "completed"
    with pytest.raises(LifecycleError):
        start_simulation(simulation_id=simulation.simulation_id, at=_NOW)


def test_start_success() -> None:
    simulation = _create()
    updated = start_simulation(simulation_id=simulation.simulation_id, at=_NOW)
    assert updated.status == "running"


def test_complete_requires_running_status() -> None:
    simulation = _create()  # still "pending"
    with pytest.raises(LifecycleError):
        complete_simulation(
            simulation_id=simulation.simulation_id,
            at=_NOW,
            outcomes=_OUTCOMES,
            worst_drawdown=Decimal("1"),
        )


def test_complete_rejects_empty_outcomes() -> None:
    simulation = _create()
    start_simulation(simulation_id=simulation.simulation_id, at=_NOW)
    with pytest.raises(ValueError, match="non-empty"):
        complete_simulation(
            simulation_id=simulation.simulation_id,
            at=_NOW,
            outcomes=(),
            worst_drawdown=Decimal("1"),
        )


def test_complete_success_derives_stats() -> None:
    simulation = _create()
    start_simulation(simulation_id=simulation.simulation_id, at=_NOW)
    updated = complete_simulation(
        simulation_id=simulation.simulation_id,
        at=_NOW,
        outcomes=_OUTCOMES,
        worst_drawdown=Decimal("120.5"),
    )
    assert updated.status == "completed"
    assert updated.best_outcome == Decimal("949")
    assert updated.median_outcome == Decimal("449.5")
    assert updated.mean_outcome == Decimal("449.5")
    assert updated.worst_drawdown == Decimal("120.5")
    assert updated.standard_deviation is not None
    assert updated.value_at_risk is None  # not yet calculated


def test_fail_requires_running_status() -> None:
    simulation = _create()  # still "pending"
    with pytest.raises(LifecycleError):
        fail_simulation(
            simulation_id=simulation.simulation_id, at=_NOW, reason="crashed"
        )


def test_fail_success() -> None:
    simulation = _create()
    start_simulation(simulation_id=simulation.simulation_id, at=_NOW)
    updated = fail_simulation(
        simulation_id=simulation.simulation_id, at=_NOW, reason="crashed"
    )
    assert updated.status == "failed"


def test_calculate_risk_metrics_requires_completed_status() -> None:
    simulation = _create()  # still "pending"
    with pytest.raises(LifecycleError):
        calculate_risk_metrics(
            simulation_id=simulation.simulation_id, at=_NOW, outcomes=_OUTCOMES
        )


def test_calculate_risk_metrics_rejects_empty_outcomes() -> None:
    simulation = _create_and_complete()
    with pytest.raises(ValueError, match="non-empty"):
        calculate_risk_metrics(
            simulation_id=simulation.simulation_id, at=_NOW, outcomes=()
        )


def test_calculate_risk_metrics_success() -> None:
    simulation = _create_and_complete()
    updated = calculate_risk_metrics(
        simulation_id=simulation.simulation_id, at=_NOW, outcomes=_OUTCOMES
    )
    assert updated.status == "completed"  # unchanged
    assert updated.value_at_risk is not None
    assert updated.conditional_value_at_risk is not None
    assert updated.conditional_value_at_risk <= updated.value_at_risk


def test_archive_legal_from_every_non_terminal_status() -> None:
    pending = _create()
    updated = archive_simulation(
        simulation_id=pending.simulation_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    completed = _create_and_complete()
    updated = archive_simulation(
        simulation_id=completed.simulation_id, at=_NOW, reason="done"
    )
    assert updated.status == "archived"


def test_archive_raises_when_already_archived() -> None:
    simulation = _create()
    archive_simulation(simulation_id=simulation.simulation_id, at=_NOW, reason="first")
    with pytest.raises(LifecycleError):
        archive_simulation(
            simulation_id=simulation.simulation_id, at=_NOW, reason="second"
        )


def test_summarize_monitoring_reflects_current_state() -> None:
    simulation = _create_and_complete()
    calculate_risk_metrics(
        simulation_id=simulation.simulation_id, at=_NOW, outcomes=_OUTCOMES
    )
    snapshot = summarize_monitoring(simulation.simulation_id)
    assert snapshot.status == "completed"
    assert snapshot.best_outcome == Decimal("949")
    assert snapshot.value_at_risk is not None
    assert snapshot.simulation_timestamp is not None
