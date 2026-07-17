"""`monte_carlo_scenario_engine.simulation` tests. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from aurum_core.monte_carlo_scenario_engine.simulation import create_simulation

_NOW = datetime.now(UTC)


def _simulation_id() -> str:
    return f"mcse-sim-test-{uuid4().hex[:12]}"


def test_create_simulation_always_registers() -> None:
    simulation = create_simulation(
        related_hypothesis_id="hyp-1",
        simulation_type="monte_carlo",
        num_iterations=10000,
        random_seed=42,
        confidence_level=Decimal("0.95"),
        created_at=_NOW,
        related_scenario_id="scen-1",
        notes="test note",
        simulation_id=_simulation_id(),
    )
    assert simulation.status == "pending"
    assert simulation.related_hypothesis_id == "hyp-1"
    assert simulation.related_scenario_id == "scen-1"
    assert simulation.num_iterations == 10000
    assert simulation.random_seed == 42
    assert simulation.confidence_level == Decimal("0.95")
    assert simulation.notes == "test note"


def test_create_simulation_generates_id_when_none_supplied() -> None:
    simulation = create_simulation(
        related_hypothesis_id="hyp-1",
        simulation_type="volatility_shock",
        num_iterations=500,
        random_seed=1,
        confidence_level=Decimal("0.9"),
        created_at=_NOW,
    )
    assert simulation.simulation_id  # non-empty, auto-generated


def test_create_simulation_defaults_related_scenario_id_to_none() -> None:
    simulation = create_simulation(
        related_hypothesis_id="hyp-1",
        simulation_type="monte_carlo",
        num_iterations=500,
        random_seed=1,
        confidence_level=Decimal("0.9"),
        created_at=_NOW,
    )
    assert simulation.related_scenario_id is None
    assert simulation.notes is None
