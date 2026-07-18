"""Experiment evidence (`docs/51` §6): store references only, never
evaluate. `attach_evidence` never dereferences a `reference_id` against
`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`
/`monte_carlo_scenario_engine`/`behavioural_finance`/`market_universe`/
anywhere else -- this module has no import path to any of them
(ADR-0035 Context). `kind` is a plain, open `str` -- mirrors
`market_universe.EvidenceKind`'s own resolution (ADR-0034), justified
here by the identical "Future modules" instruction wording.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.research_registry import repository
from aurum_core.research_registry.events import record_event
from aurum_core.research_registry.lifecycle import LifecycleError

KNOWN_EVIDENCE_KINDS: frozenset[str] = frozenset(
    {
        "relationship_discovery",
        "hypothesis_engine",
        "validation_evidence_engine",
        "monte_carlo_scenario_engine",
        "behavioural_finance",
        "market_universe",
    }
)
"""Documented reference set only -- `kind` is never validated against
this set, so a genuinely future module needs no code change here to
become a legal evidence source."""


@dataclass(frozen=True, slots=True, kw_only=True)
class EvidenceReference:
    kind: str
    reference_id: str
    description: str | None = None


def attach_evidence(
    *,
    experiment_id: str,
    references: tuple[EvidenceReference, ...],
    at: datetime,
) -> repository.ResearchExperiment:
    """`docs/51` §5.3/§6. Legal any time before `archived` -- appends to
    the event log, never overwrites a prior attachment."""
    if not references:
        raise ValueError("references must be non-empty")
    for reference in references:
        if not reference.kind.strip():
            raise ValueError("kind must be a non-empty string")
        if not reference.reference_id.strip():
            raise ValueError("reference_id must be a non-empty string")

    current = repository.assemble_experiment(experiment_id)
    if current.status == "archived":
        raise LifecycleError(
            f"cannot attach evidence to an archived experiment {experiment_id!r}"
        )

    record_event(
        experiment_id=experiment_id,
        kind="EVIDENCE_ATTACHED",
        payload={
            "references": [
                {
                    "kind": reference.kind,
                    "reference_id": reference.reference_id,
                    "description": reference.description,
                }
                for reference in references
            ]
        },
        recorded_at=at,
    )
    return repository.assemble_experiment(experiment_id)
