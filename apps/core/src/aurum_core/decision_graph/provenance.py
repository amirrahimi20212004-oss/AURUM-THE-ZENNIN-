"""`build_decision_provenance` (Milestone 63, `docs/82` "Decision
Provenance") -- the complete, auditable decision history for one graph
run: execution plan version, graph version, state sequence, real
inputs/outputs per state, validation results, verification results,
confidence, recovery events, escalations, and the final outcome. Every
field is aggregated purely from an already-produced `ExecutionPlan`
and `ExecutionTrace` -- **never re-executes anything, never re-derives
a value the engine did not already record**.

**"Confidence calculations" is disclosed, not computed here.** This
package contains no forecasting, scoring, or confidence-computation
logic of its own (`docs/81` §1's own "infrastructure only" scope) --
`final_confidence` is whatever a caller-supplied `final_recommendation`
state wrote into the shared context, surfaced unchanged. There is no
confidence *calculation* to expose beyond that single recorded value.
"""

from dataclasses import dataclass

from aurum_core.decision_graph.context import JsonValue
from aurum_core.decision_graph.plan import ExecutionPlan
from aurum_core.decision_graph.state_machine import RunState
from aurum_core.decision_graph.trace import (
    ExecutionTrace,
    RecoveryAttempt,
    StateExecutionRecord,
    VerificationSnapshot,
)

_VALIDATION_STATE_NAME = "data_validation"
"""The one milestone-named state (`docs/81` §3) whose own recorded
outcome this module treats as "validation results" -- a real, already-
recorded fact, deliberately distinct from the dedicated verification
gate (`docs/81` §11/§13, `verification_results` below). Neither is
conflated with the other: a plan without a state literally named
`"data_validation"` simply reports an empty `validation_results`,
never a fabricated one."""


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionProvenance:
    """The complete, auditable decision history for one run -- every
    field the milestone's own Decision Provenance section names,
    verbatim."""

    run_id: str
    plan_id: str
    plan_version: str
    plan_hash: str
    graph_version: str
    state_sequence: tuple[str, ...]
    execution_records: tuple[StateExecutionRecord, ...]
    validation_results: tuple[StateExecutionRecord, ...]
    verification_results: tuple[VerificationSnapshot, ...]
    final_confidence: float | None
    recovery_events: tuple[RecoveryAttempt, ...]
    escalations: tuple[RecoveryAttempt, ...]
    final_outcome: RunState

    def to_json_dict(self) -> dict[str, JsonValue]:
        """Every field, JSON-safe -- mirrors `ExecutionTrace.
        to_json_dict`'s own flattening discipline."""
        return {
            "run_id": self.run_id,
            "plan_id": self.plan_id,
            "plan_version": self.plan_version,
            "plan_hash": self.plan_hash,
            "graph_version": self.graph_version,
            "state_sequence": list(self.state_sequence),
            "execution_records": [
                {
                    "state_name": r.state_name,
                    "inputs": dict(r.inputs),
                    "outputs": dict(r.outputs),
                    "metrics": dict(r.metrics),
                    "success": r.success,
                }
                for r in self.execution_records
            ],
            "validation_results": [
                {
                    "state_name": r.state_name,
                    "inputs": dict(r.inputs),
                    "outputs": dict(r.outputs),
                    "success": r.success,
                }
                for r in self.validation_results
            ],
            "verification_results": [
                {
                    "state_name": snapshot.state_name,
                    "passed": snapshot.passed,
                    "results": [
                        {
                            "name": result.name,
                            "passed": result.passed,
                            "detail": result.detail,
                        }
                        for result in snapshot.results
                    ],
                }
                for snapshot in self.verification_results
            ],
            "final_confidence": self.final_confidence,
            "recovery_events": [
                {
                    "state_name": a.state_name,
                    "kind": a.kind,
                    "attempt_number": a.attempt_number,
                    "succeeded": a.succeeded,
                }
                for a in self.recovery_events
            ],
            "escalations": [
                {
                    "state_name": a.state_name,
                    "attempt_number": a.attempt_number,
                }
                for a in self.escalations
            ],
            "final_outcome": self.final_outcome,
        }


def build_decision_provenance(
    *, plan: ExecutionPlan, trace: ExecutionTrace
) -> DecisionProvenance:
    """Milestone 63. The one constructor every caller should use --
    pure aggregation, no computation."""
    validation_results = tuple(
        record
        for record in trace.execution_records
        if record.state_name == _VALIDATION_STATE_NAME
    )
    escalations = tuple(
        attempt for attempt in trace.recovery_attempts if attempt.kind == "escalate"
    )
    return DecisionProvenance(
        run_id=trace.run_id,
        plan_id=plan.plan_id,
        plan_version=plan.version,
        plan_hash=plan.plan_hash,
        graph_version=trace.graph_version,
        state_sequence=tuple(record.state_name for record in trace.execution_records),
        execution_records=trace.execution_records,
        validation_results=validation_results,
        verification_results=trace.verification_reports,
        final_confidence=trace.final_confidence,
        recovery_events=trace.recovery_attempts,
        escalations=escalations,
        final_outcome=trace.final_run_state,
    )
