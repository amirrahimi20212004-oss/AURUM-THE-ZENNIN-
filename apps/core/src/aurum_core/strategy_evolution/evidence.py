"""Strategy evidence (`docs/52` §6): store references only, never
evaluate. `attach_evidence` never dereferences a `reference_id` against
`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`
/`monte_carlo_scenario_engine`/`behavioural_finance`/`market_universe`/
`research_registry`/anywhere else -- this module has no import path to
any of them (ADR-0036 Context). `kind` is a plain, open `str` -- mirrors
`market_universe`/`research_registry`'s own resolution. Scoped to
`Strategy` only -- neither `StrategyRevision` nor `StrategyEvaluation`
carries an evidence field (ADR-0036 Context).
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.strategy_evolution import repository
from aurum_core.strategy_evolution.events import record_event
from aurum_core.strategy_evolution.lifecycle import LifecycleError

KNOWN_EVIDENCE_KINDS: frozenset[str] = frozenset(
    {
        "relationship_discovery",
        "hypothesis_engine",
        "validation_evidence_engine",
        "monte_carlo_scenario_engine",
        "behavioural_finance",
        "market_universe",
        "research_registry",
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
    strategy_id: str,
    references: tuple[EvidenceReference, ...],
    at: datetime,
) -> repository.Strategy:
    """`docs/52` §5.3/§6. Legal any time before `archived` -- appends to
    the event log, never overwrites a prior attachment."""
    if not references:
        raise ValueError("references must be non-empty")
    for reference in references:
        if not reference.kind.strip():
            raise ValueError("kind must be a non-empty string")
        if not reference.reference_id.strip():
            raise ValueError("reference_id must be a non-empty string")

    current = repository.assemble_strategy(strategy_id)
    if current.status == "archived":
        raise LifecycleError(
            f"cannot attach evidence to an archived strategy {strategy_id!r}"
        )

    record_event(
        strategy_id=strategy_id,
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
    return repository.assemble_strategy(strategy_id)
