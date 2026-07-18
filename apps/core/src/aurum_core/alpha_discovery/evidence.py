"""Alpha evidence (`docs/53` §6): a first-class, separately-persisted
entity -- a genuine architectural change from every evidence design
since `hypothesis_engine` (M28), where references lived only inside an
`EVIDENCE_ATTACHED` event's JSONB payload (ADR-0037 Context).
`attach_evidence` never dereferences `reference` against
`market_universe`/`relationship_discovery`/`hypothesis_engine`/
`validation_evidence_engine`/`monte_carlo_scenario_engine`/
`behavioural_finance`/`research_registry`/`strategy_evolution`/
anywhere else -- this module has no import path to any of them.
`evidence_type` is a plain, open `str`.
"""

from datetime import datetime

from aurum_core.alpha_discovery import events, repository
from aurum_core.alpha_discovery.lifecycle import LifecycleError
from aurum_core.common.identifiers import new_id

KNOWN_EVIDENCE_TYPES: frozenset[str] = frozenset(
    {
        "market_universe",
        "relationship_discovery",
        "hypothesis_engine",
        "validation_evidence_engine",
        "monte_carlo_scenario_engine",
        "behavioural_finance",
        "research_registry",
        "strategy_evolution",
    }
)
"""Documented reference set only -- `evidence_type` is never validated
against this set, so a genuinely future module needs no code change
here to become a legal evidence source."""


def attach_evidence(
    *,
    alpha_candidate_id: str,
    evidence_type: str,
    reference: str,
    summary: str,
    at: datetime,
    evidence_id: str | None = None,
) -> repository.AlphaEvidence:
    """`docs/53` §5.2/§6. Legal any time before `archived`. Inserts a
    real `AlphaEvidence` row, then records a bookkeeping-only
    `EVIDENCE_ATTACHED` event on the candidate's own timeline (ADR-0037
    Decision)."""
    if not evidence_type.strip():
        raise ValueError("evidence_type must be a non-empty string")
    if not reference.strip():
        raise ValueError("reference must be a non-empty string")
    if not summary.strip():
        raise ValueError("summary must be a non-empty string")

    current = repository.assemble_candidate(alpha_candidate_id)
    if current.status == "archived":
        raise LifecycleError(
            f"cannot attach evidence to an archived alpha candidate "
            f"{alpha_candidate_id!r}"
        )

    resolved_id = evidence_id or new_id()
    repository.insert_evidence(
        evidence_id=resolved_id,
        alpha_candidate_id=alpha_candidate_id,
        evidence_type=evidence_type,
        reference=reference,
        summary=summary,
        created_at=at,
    )
    events.record_event(
        alpha_candidate_id=alpha_candidate_id,
        kind="EVIDENCE_ATTACHED",
        payload={"evidence_id": resolved_id, "evidence_type": evidence_type},
        recorded_at=at,
    )
    return repository.assemble_evidence(resolved_id)
