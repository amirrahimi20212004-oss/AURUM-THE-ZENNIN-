"""The top-level orchestration entry point (`docs/70` §4/§10, ADR-0054).
`open_operator_session` is the one function most callers need -- it
bundles a full `OperatorSnapshot` together with a per-opportunity and
per-decision `OperatorExplanation`, all computed from the identical
`OperatorFacts` gathered once, at one `as_of` instant.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.common.time import require_utc
from aurum_core.operator.operator_intelligence.explanation import (
    OperatorExplanation,
    explain_decision,
    explain_opportunity,
)
from aurum_core.operator.operator_intelligence.facts import OperatorEvidenceInput
from aurum_core.operator.operator_intelligence.snapshot import (
    OperatorSnapshot,
    build_operator_snapshot,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class OperatorSession:
    session_id: str
    operator_id: str | None
    opened_at: datetime
    snapshot: OperatorSnapshot
    opportunity_explanations: dict[str, OperatorExplanation]
    decision_explanation: OperatorExplanation


def open_operator_session(
    *,
    at: datetime,
    operator_id: str | None = None,
    evidence: OperatorEvidenceInput | None = None,
    session_id: str | None = None,
) -> OperatorSession:
    """`docs/70` §4/§10. Never persists anything -- `operator_intelligence`
    owns no schema (ADR-0054 Context); a session is a fresh, reproducible
    computation over already-governed facts, not a stateful row."""
    require_utc(at, field_name="at")
    snapshot = build_operator_snapshot(as_of=at, evidence=evidence)
    opportunity_explanations = {
        opportunity_id: explain_opportunity(
            snapshot.facts, opportunity_id=opportunity_id
        )
        for opportunity_id in snapshot.facts.opportunities
    }
    decision_explanation = explain_decision(snapshot.facts)
    resolved_session_id = session_id or new_id()

    return OperatorSession(
        session_id=resolved_session_id,
        operator_id=operator_id,
        opened_at=at,
        snapshot=snapshot,
        opportunity_explanations=opportunity_explanations,
        decision_explanation=decision_explanation,
    )
