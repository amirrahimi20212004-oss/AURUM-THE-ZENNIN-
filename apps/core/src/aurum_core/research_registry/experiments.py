"""The one-shot creation entry point (`docs/51` §5.2): `create_experiment`
reaches only the first status (`created`) -- every subsequent transition
lives in `monitoring.py`, mirroring every prior module's identical
"create reaches the first status only" split. Always registers -- there
is no gate here. `related_hypothesis`/`related_relationship`/
`related_strategy`/`dataset_reference`/`parameter_reference` are opaque,
caller-supplied strings, never dereferenced (ADR-0035 Context).
"""

from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.research_registry import events, repository


def create_experiment(
    *,
    experiment_name: str,
    experiment_type: str,
    source_module: str,
    created_at: datetime,
    related_hypothesis: str | None = None,
    related_relationship: str | None = None,
    related_strategy: str | None = None,
    dataset_reference: str | None = None,
    parameter_reference: str | None = None,
    experiment_id: str | None = None,
    notes: str | None = None,
) -> repository.ResearchExperiment:
    """`docs/51` §5.2. Always registers -- no significance gate exists
    this milestone, mirroring `hypothesis_engine.create_hypothesis`/
    `validation_evidence_engine.create_validation`/
    `monte_carlo_scenario_engine.create_simulation`/`behavioural_
    finance.register_observation`, not `relationship_discovery.
    discover_relationship`'s structural refusal."""
    resolved_id = experiment_id or new_id()
    repository.insert_experiment(
        experiment_id=resolved_id,
        experiment_name=experiment_name,
        experiment_type=experiment_type,
        source_module=source_module,
        created_at=created_at,
        related_hypothesis=related_hypothesis,
        related_relationship=related_relationship,
        related_strategy=related_strategy,
        dataset_reference=dataset_reference,
        parameter_reference=parameter_reference,
        notes=notes,
    )
    events.record_event(
        experiment_id=resolved_id,
        kind="CREATED",
        payload={
            "experiment_name": experiment_name,
            "experiment_type": experiment_type,
            "source_module": source_module,
        },
        recorded_at=created_at,
    )
    return repository.assemble_experiment(resolved_id)
