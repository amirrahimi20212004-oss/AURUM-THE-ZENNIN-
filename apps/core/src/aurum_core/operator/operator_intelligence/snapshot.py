"""The full point-in-time frozen bundle (`docs/70` §4, ADR-0054).
`OperatorSnapshot` is the base unit both a live `OperatorSession` and
historical `OperatorTimeline` reconstruction are built from -- calling
`build_operator_snapshot(as_of=X)` twice with the identical `X` and the
identical underlying (immutable) governed data always produces an
identical snapshot, satisfying "Full reproducibility"/"Complete
auditability" by construction.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.operator.operator_intelligence.facts import (
    OperatorEvidenceInput,
    OperatorFacts,
    gather_operator_facts,
)
from aurum_core.operator.operator_intelligence.plan import (
    DailyOperatorPlan,
    build_daily_operator_plan,
)
from aurum_core.operator.operator_intelligence.readiness import (
    OperatorReadinessAssessment,
)
from aurum_core.operator.operator_intelligence.state import (
    OperatorState,
    build_operator_state,
)
from aurum_core.operator.operator_intelligence.summary import (
    OperatorDigest,
    build_operator_digest,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class OperatorSnapshot:
    as_of: datetime
    facts: OperatorFacts
    readiness: OperatorReadinessAssessment
    plan: DailyOperatorPlan
    digest: OperatorDigest
    state: OperatorState


def build_operator_snapshot(
    *, as_of: datetime, evidence: OperatorEvidenceInput | None = None
) -> OperatorSnapshot:
    """`docs/70` §4/§10. The single function every other top-level
    entry point (`OperatorSession`, `OperatorTimeline`) is built from."""
    facts = gather_operator_facts(as_of=as_of, evidence=evidence)
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    state = build_operator_state(facts, plan=plan, digest=digest)
    return OperatorSnapshot(
        as_of=as_of,
        facts=facts,
        readiness=plan.readiness,
        plan=plan,
        digest=digest,
        state=state,
    )
