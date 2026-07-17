"""The one-shot creation entry point (`docs/48` §5.3): `create_simulation`
reaches only the **first** status (`pending`) -- every subsequent
transition lives in `monitoring.py`, mirroring every prior module's
identical "create reaches the first status only" split. Always
registers -- there is no gate here.
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.monte_carlo_scenario_engine import events, repository
from aurum_core.monte_carlo_scenario_engine.lifecycle import SimulationType


def create_simulation(
    *,
    related_hypothesis_id: str,
    simulation_type: SimulationType,
    num_iterations: int,
    random_seed: int,
    confidence_level: Decimal,
    created_at: datetime,
    related_scenario_id: str | None = None,
    simulation_id: str | None = None,
    notes: str | None = None,
) -> repository.Simulation:
    """`docs/48` §5.3. `num_iterations`/`random_seed`/`confidence_level`
    are fixed configuration decided before running (ADR-0032 Decision)
    -- "Fixed random seeds for reproducibility." `related_hypothesis_id`/
    `related_scenario_id` are opaque, stored-only references."""
    resolved_id = simulation_id or new_id()
    repository.insert_simulation(
        simulation_id=resolved_id,
        related_hypothesis_id=related_hypothesis_id,
        related_scenario_id=related_scenario_id,
        simulation_type=simulation_type,
        num_iterations=num_iterations,
        random_seed=random_seed,
        confidence_level=confidence_level,
        created_at=created_at,
        notes=notes,
    )
    events.record_event(
        simulation_id=resolved_id,
        kind="CREATED",
        payload={
            "related_hypothesis_id": related_hypothesis_id,
            "related_scenario_id": related_scenario_id,
            "simulation_type": simulation_type,
            "num_iterations": num_iterations,
            "random_seed": random_seed,
            "confidence_level": str(confidence_level),
        },
        recorded_at=created_at,
    )
    return repository.assemble_simulation(resolved_id)
