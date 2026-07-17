"""`monte_carlo_scenario_engine.repository` tests. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.monte_carlo_scenario_engine.events import (
    record_event,
    record_scenario_event,
)
from aurum_core.monte_carlo_scenario_engine.lifecycle import ScenarioType
from aurum_core.monte_carlo_scenario_engine.repository import (
    DuplicateScenarioError,
    DuplicateSimulationError,
    assemble_scenario,
    assemble_simulation,
    insert_scenario,
    insert_simulation,
    list_by_hypothesis,
    list_by_scenario,
    list_by_simulation_type,
    list_by_status,
    list_scenarios,
)

_NOW = datetime.now(UTC)


def _simulation_id() -> str:
    return f"mcse-sim-repo-test-{uuid4().hex[:12]}"


def _scenario_id() -> str:
    return f"mcse-scen-repo-test-{uuid4().hex[:12]}"


def test_insert_simulation_creates_row_with_no_events_yet() -> None:
    simulation_id = _simulation_id()
    insert_simulation(
        simulation_id=simulation_id,
        related_hypothesis_id="hyp-1",
        simulation_type="monte_carlo",
        num_iterations=1000,
        random_seed=42,
        confidence_level=Decimal("0.95"),
        created_at=_NOW,
        notes="test note",
    )
    simulation = assemble_simulation(simulation_id)
    assert simulation.status == "pending"
    assert simulation.related_hypothesis_id == "hyp-1"
    assert simulation.num_iterations == 1000
    assert simulation.random_seed == 42
    assert simulation.confidence_level == Decimal("0.95")
    assert simulation.worst_drawdown is None
    assert simulation.notes == "test note"
    assert simulation.simulation_timestamp == simulation.created_at


def test_insert_simulation_rejects_duplicate_id() -> None:
    simulation_id = _simulation_id()
    insert_simulation(
        simulation_id=simulation_id,
        related_hypothesis_id="hyp-1",
        simulation_type="monte_carlo",
        num_iterations=1000,
        random_seed=42,
        confidence_level=Decimal("0.95"),
        created_at=_NOW,
    )
    with pytest.raises(DuplicateSimulationError):
        insert_simulation(
            simulation_id=simulation_id,
            related_hypothesis_id="hyp-2",
            simulation_type="gap_risk",
            num_iterations=500,
            random_seed=1,
            confidence_level=Decimal("0.9"),
            created_at=_NOW,
        )


def test_insert_simulation_rejects_unknown_simulation_type() -> None:
    with pytest.raises(ValueError, match="simulation_type"):
        insert_simulation(
            simulation_id=_simulation_id(),
            related_hypothesis_id="hyp-1",
            simulation_type="not_a_real_type",  # type: ignore[arg-type]
            num_iterations=1000,
            random_seed=42,
            confidence_level=Decimal("0.95"),
            created_at=_NOW,
        )


def test_insert_simulation_rejects_zero_iterations() -> None:
    with pytest.raises(ValueError, match="num_iterations"):
        insert_simulation(
            simulation_id=_simulation_id(),
            related_hypothesis_id="hyp-1",
            simulation_type="monte_carlo",
            num_iterations=0,
            random_seed=42,
            confidence_level=Decimal("0.95"),
            created_at=_NOW,
        )


def test_insert_simulation_rejects_out_of_range_confidence_level() -> None:
    with pytest.raises(ValueError, match="confidence_level"):
        insert_simulation(
            simulation_id=_simulation_id(),
            related_hypothesis_id="hyp-1",
            simulation_type="monte_carlo",
            num_iterations=1000,
            random_seed=42,
            confidence_level=Decimal("1.5"),
            created_at=_NOW,
        )


def test_assemble_simulation_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_simulation(_simulation_id())


def test_simulation_status_resolves_from_latest_event() -> None:
    simulation_id = _simulation_id()
    insert_simulation(
        simulation_id=simulation_id,
        related_hypothesis_id="hyp-1",
        simulation_type="monte_carlo",
        num_iterations=1000,
        random_seed=42,
        confidence_level=Decimal("0.95"),
        created_at=_NOW,
    )
    record_event(
        simulation_id=simulation_id, kind="CREATED", payload={}, recorded_at=_NOW
    )
    assert assemble_simulation(simulation_id).status == "pending"

    record_event(
        simulation_id=simulation_id, kind="STARTED", payload={}, recorded_at=_NOW
    )
    assert assemble_simulation(simulation_id).status == "running"

    record_event(
        simulation_id=simulation_id,
        kind="COMPLETED",
        payload={
            "best_outcome": "10",
            "median_outcome": "5",
            "mean_outcome": "5.5",
            "standard_deviation": "2.1",
            "worst_drawdown": "3.5",
        },
        recorded_at=_NOW,
    )
    simulation = assemble_simulation(simulation_id)
    assert simulation.status == "completed"
    assert simulation.best_outcome == Decimal("10")
    assert simulation.worst_drawdown == Decimal("3.5")

    record_event(
        simulation_id=simulation_id,
        kind="RISK_METRICS_CALCULATED",
        payload={"value_at_risk": "-1.2", "conditional_value_at_risk": "-2.4"},
        recorded_at=_NOW,
    )
    simulation = assemble_simulation(simulation_id)
    assert simulation.status == "completed"  # unchanged
    assert simulation.value_at_risk == Decimal("-1.2")
    assert simulation.conditional_value_at_risk == Decimal("-2.4")

    record_event(
        simulation_id=simulation_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_simulation(simulation_id).status == "archived"


def test_list_by_hypothesis_filters() -> None:
    marker = f"HYP-MARKER-{uuid4().hex[:8]}"
    simulation_id = _simulation_id()
    insert_simulation(
        simulation_id=simulation_id,
        related_hypothesis_id=marker,
        simulation_type="monte_carlo",
        num_iterations=1000,
        random_seed=42,
        confidence_level=Decimal("0.95"),
        created_at=_NOW,
    )
    found = list_by_hypothesis(marker)
    assert [s.simulation_id for s in found] == [simulation_id]


def test_list_by_simulation_type_filters() -> None:
    marker = f"TYPE-MARKER-{uuid4().hex[:8]}"
    simulation_id = _simulation_id()
    insert_simulation(
        simulation_id=simulation_id,
        related_hypothesis_id=marker,
        simulation_type="gap_risk",
        num_iterations=1000,
        random_seed=42,
        confidence_level=Decimal("0.95"),
        created_at=_NOW,
    )
    mine = [
        s
        for s in list_by_simulation_type("gap_risk")
        if s.related_hypothesis_id == marker
    ]
    assert [s.simulation_id for s in mine] == [simulation_id]


def test_list_by_status_filters() -> None:
    marker = f"STATUS-MARKER-{uuid4().hex[:8]}"
    pending_id = _simulation_id()
    insert_simulation(
        simulation_id=pending_id,
        related_hypothesis_id=marker,
        simulation_type="monte_carlo",
        num_iterations=1000,
        random_seed=42,
        confidence_level=Decimal("0.95"),
        created_at=_NOW,
    )
    running_id = _simulation_id()
    insert_simulation(
        simulation_id=running_id,
        related_hypothesis_id=marker,
        simulation_type="monte_carlo",
        num_iterations=1000,
        random_seed=42,
        confidence_level=Decimal("0.95"),
        created_at=_NOW,
    )
    record_event(simulation_id=running_id, kind="STARTED", payload={}, recorded_at=_NOW)

    pending_only = [
        s for s in list_by_status("pending") if s.related_hypothesis_id == marker
    ]
    assert [s.simulation_id for s in pending_only] == [pending_id]

    running_only = [
        s for s in list_by_status("running") if s.related_hypothesis_id == marker
    ]
    assert [s.simulation_id for s in running_only] == [running_id]


def test_list_by_scenario_filters() -> None:
    marker = f"SCEN-MARKER-{uuid4().hex[:8]}"
    simulation_id = _simulation_id()
    insert_simulation(
        simulation_id=simulation_id,
        related_hypothesis_id="hyp-1",
        related_scenario_id=marker,
        simulation_type="monte_carlo",
        num_iterations=1000,
        random_seed=42,
        confidence_level=Decimal("0.95"),
        created_at=_NOW,
    )
    found = list_by_scenario(marker)
    assert [s.simulation_id for s in found] == [simulation_id]


def test_insert_scenario_creates_row_with_no_events_yet() -> None:
    scenario_id = _scenario_id()
    insert_scenario(
        scenario_id=scenario_id,
        name="test scenario",
        description="test description",
        scenario_type="volatility_shock",
        created_at=_NOW,
    )
    scenario = assemble_scenario(scenario_id)
    assert scenario.status == "active"
    assert scenario.parameters == {}
    assert scenario.name == "test scenario"


def test_insert_scenario_rejects_duplicate_id() -> None:
    scenario_id = _scenario_id()
    insert_scenario(
        scenario_id=scenario_id,
        name="a",
        description="d",
        scenario_type="monte_carlo",
        created_at=_NOW,
    )
    with pytest.raises(DuplicateScenarioError):
        insert_scenario(
            scenario_id=scenario_id,
            name="b",
            description="d2",
            scenario_type="gap_risk",
            created_at=_NOW,
        )


def test_insert_scenario_rejects_unknown_scenario_type() -> None:
    with pytest.raises(ValueError, match="scenario_type"):
        insert_scenario(
            scenario_id=_scenario_id(),
            name="a",
            description="d",
            scenario_type="not_a_real_type",  # type: ignore[arg-type]
            created_at=_NOW,
        )


def test_assemble_scenario_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_scenario(_scenario_id())


def test_scenario_status_resolves_from_latest_event() -> None:
    scenario_id = _scenario_id()
    insert_scenario(
        scenario_id=scenario_id,
        name="a",
        description="d",
        scenario_type="monte_carlo",
        created_at=_NOW,
    )
    record_scenario_event(
        scenario_id=scenario_id,
        kind="REGISTERED",
        payload={"parameters": {"shock": "0.1"}},
        recorded_at=_NOW,
    )
    scenario = assemble_scenario(scenario_id)
    assert scenario.status == "active"
    assert scenario.parameters == {"shock": "0.1"}

    record_scenario_event(
        scenario_id=scenario_id,
        kind="UPDATED",
        payload={"parameters": {"shock": "0.2", "extra": "1"}},
        recorded_at=_NOW,
    )
    scenario = assemble_scenario(scenario_id)
    assert scenario.parameters == {"shock": "0.2", "extra": "1"}

    record_scenario_event(
        scenario_id=scenario_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_scenario(scenario_id).status == "archived"


def test_list_scenarios_filters_by_status_and_type() -> None:
    # `scenario_type` is a closed vocabulary, unlike an open string
    # field -- it cannot be uuid-suffixed to scope this test against
    # the shared, persistent test DB, so results are filtered down to
    # this test's own created ids instead (never asserting on a query's
    # full contents), the same discipline `test_relationship_discovery_
    # queue.py`'s own module docstring already established.
    marker_type: ScenarioType = "liquidity_stress"
    active_id = _scenario_id()
    insert_scenario(
        scenario_id=active_id,
        name="active one",
        description="d",
        scenario_type=marker_type,
        created_at=_NOW,
    )
    archived_id = _scenario_id()
    insert_scenario(
        scenario_id=archived_id,
        name="archived one",
        description="d",
        scenario_type=marker_type,
        created_at=_NOW,
    )
    record_scenario_event(
        scenario_id=archived_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )

    mine = {active_id, archived_id}
    active_only = [
        s
        for s in list_scenarios(status="active")
        if s.scenario_type == marker_type and s.scenario_id in mine
    ]
    assert [s.scenario_id for s in active_only] == [active_id]

    archived_only = [
        s
        for s in list_scenarios(status="archived")
        if s.scenario_type == marker_type and s.scenario_id in mine
    ]
    assert [s.scenario_id for s in archived_only] == [archived_id]
