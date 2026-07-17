"""The entire Scenario Library lifecycle (`docs/48` §5.2/§5.4/§8) --
unlike Simulation, Scenario has only two statuses, so every operation
fits in this one file: `register_scenario` (-> active, always
registers, no gate), `update_scenario` (bookkeeping only, fully
replaces `parameters`, never changes status), `archive_scenario`
(-> archived, terminal).
"""

from collections.abc import Mapping
from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.monte_carlo_scenario_engine import events, repository
from aurum_core.monte_carlo_scenario_engine.lifecycle import (
    LifecycleError,
    ScenarioType,
    assert_legal_scenario_transition,
)


def register_scenario(
    *,
    name: str,
    description: str,
    scenario_type: ScenarioType,
    created_at: datetime,
    scenario_id: str | None = None,
    parameters: Mapping[str, str] | None = None,
) -> repository.Scenario:
    """`docs/48` §5.2/§8. Always registers -- no significance gate
    exists here."""
    resolved_parameters = dict(parameters) if parameters is not None else {}
    resolved_id = scenario_id or new_id()
    repository.insert_scenario(
        scenario_id=resolved_id,
        name=name,
        description=description,
        scenario_type=scenario_type,
        created_at=created_at,
    )
    events.record_scenario_event(
        scenario_id=resolved_id,
        kind="REGISTERED",
        payload={
            "name": name,
            "scenario_type": scenario_type,
            "parameters": resolved_parameters,
        },
        recorded_at=created_at,
    )
    return repository.assemble_scenario(resolved_id)


def update_scenario(
    *, scenario_id: str, at: datetime, parameters: Mapping[str, str]
) -> repository.Scenario:
    """`docs/48` §5.2/§8: bookkeeping only, never changes `status`.
    Fully replaces the stored `parameters` mapping -- the same "latest
    event wins" convention `research_scheduler.REPRIORITIZED` already
    established for its own single-field replacement."""
    current = repository.assemble_scenario(scenario_id)
    if current.status == "archived":
        raise LifecycleError(f"cannot update an archived scenario {scenario_id!r}")
    events.record_scenario_event(
        scenario_id=scenario_id,
        kind="UPDATED",
        payload={"parameters": dict(parameters)},
        recorded_at=at,
    )
    return repository.assemble_scenario(scenario_id)


def archive_scenario(
    *, scenario_id: str, at: datetime, reason: str
) -> repository.Scenario:
    """`docs/48` §5.2/§8: `active` -> `archived`, terminal."""
    current = repository.assemble_scenario(scenario_id)
    assert_legal_scenario_transition(current.status, "archived")
    events.record_scenario_event(
        scenario_id=scenario_id,
        kind="ARCHIVED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_scenario(scenario_id)
