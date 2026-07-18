"""Behavioural evidence (`docs/49` §6): store references only, never
evaluate. `associate_evidence` never dereferences a `reference_id`
against `relationship_discovery`/`hypothesis_engine`/
`validation_evidence_engine`/`knowledge_graph`/anywhere else -- this
module has no import path to any of them (ADR-0033 Context).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, get_args

from aurum_core.behavioural_finance import repository
from aurum_core.behavioural_finance.events import record_event
from aurum_core.behavioural_finance.lifecycle import LifecycleError

EvidenceKind = Literal[
    "statistical_observation",
    "market_observation",
    "relationship",
    "knowledge_graph_entity",
    "validation_record",
    "research_note",
]
ALL_EVIDENCE_KINDS: frozenset[str] = frozenset(get_args(EvidenceKind))


@dataclass(frozen=True, slots=True, kw_only=True)
class EvidenceReference:
    kind: EvidenceKind
    reference_id: str
    description: str | None = None


def associate_evidence(
    *,
    observation_id: str,
    references: tuple[EvidenceReference, ...],
    at: datetime,
) -> repository.Observation:
    """`docs/49` §5.2/§6. Legal any time before `archived` -- appends to
    the event log, never overwrites a prior association."""
    if not references:
        raise ValueError("references must be non-empty")
    for reference in references:
        if reference.kind not in ALL_EVIDENCE_KINDS:
            raise ValueError(f"unknown evidence kind {reference.kind!r}")
        if not reference.reference_id.strip():
            raise ValueError("reference_id must be a non-empty string")

    current = repository.assemble_observation(observation_id)
    if current.status == "archived":
        raise LifecycleError(
            f"cannot associate evidence with an archived observation "
            f"{observation_id!r}"
        )

    record_event(
        observation_id=observation_id,
        kind="EVIDENCE_ASSOCIATED",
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
    return repository.assemble_observation(observation_id)
