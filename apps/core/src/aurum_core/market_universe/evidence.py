"""Relationship evidence (`docs/50` §6): store references only, never
evaluate. `attach_evidence` never dereferences a `reference_id` against
`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`
/`monte_carlo_scenario_engine`/`behavioural_finance`/anywhere else --
this module has no import path to any of them (ADR-0034 Context).
`kind` is a plain, open `str` -- a disclosed divergence from
`behavioural_finance.EvidenceKind`'s closed six-value `Literal`
(ADR-0033), justified by the instruction's own evidence-source list
ending in "Future modules" (ADR-0034 Context).
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.market_universe import repository
from aurum_core.market_universe.events import record_relationship_event
from aurum_core.market_universe.lifecycle import LifecycleError

KNOWN_EVIDENCE_KINDS: frozenset[str] = frozenset(
    {
        "relationship_discovery",
        "hypothesis_engine",
        "validation_evidence_engine",
        "monte_carlo_scenario_engine",
        "behavioural_finance",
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
    relationship_id: str,
    references: tuple[EvidenceReference, ...],
    at: datetime,
) -> repository.Relationship:
    """`docs/50` §5.2/§6. Legal any time before `retired` -- appends to
    the event log, never overwrites a prior attachment."""
    if not references:
        raise ValueError("references must be non-empty")
    for reference in references:
        if not reference.kind.strip():
            raise ValueError("kind must be a non-empty string")
        if not reference.reference_id.strip():
            raise ValueError("reference_id must be a non-empty string")

    current = repository.assemble_relationship(relationship_id)
    if current.status == "retired":
        raise LifecycleError(
            f"cannot attach evidence to a retired relationship {relationship_id!r}"
        )

    record_relationship_event(
        relationship_id=relationship_id,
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
    return repository.assemble_relationship(relationship_id)
