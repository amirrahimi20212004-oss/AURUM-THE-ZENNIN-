"""`build_execution_report` (Milestone 63, `docs/82` "Execution
Reports") -- a `GraphExecutionReport` for one run, every field the
milestone names verbatim, JSON-exportable. Reuses `observability.
compute_metrics` for per-state runtime rather than duplicating that
computation -- `compute_metrics((trace,))` over a single-element tuple
gives exactly this one run's own `node_runtime`.
"""

import json
from dataclasses import dataclass

from aurum_core.decision_graph.context import JsonValue
from aurum_core.decision_graph.observability import NodeRuntimeStats, compute_metrics
from aurum_core.decision_graph.trace import ExecutionTrace

_COMPLETE_STATE_NAME = "complete"
_FINAL_RECOMMENDATION_STATE_NAME = "final_recommendation"


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphExecutionReport:
    """`docs/82` "Execution Reports" -- every named field, verbatim.
    `workflow_id`/`plan_version` are caller-supplied (this package
    itself is domain-agnostic and knows nothing of `research_
    orchestrator`'s own `ResearchWorkflow`, and does not import
    `plan.py` here -- see the layer table)."""

    run_id: str
    workflow_id: str | None
    graph_version: str
    plan_version: str | None
    total_runtime_seconds: float | None
    per_state_runtime: tuple[NodeRuntimeStats, ...]
    retry_count: int
    recovery_count: int
    escalation_count: int
    transition_count: int
    success: bool
    final_confidence: float | None
    recommendation_summary: str | None

    def to_json_dict(self) -> dict[str, JsonValue]:
        return {
            "run_id": self.run_id,
            "workflow_id": self.workflow_id,
            "graph_version": self.graph_version,
            "plan_version": self.plan_version,
            "total_runtime_seconds": self.total_runtime_seconds,
            "per_state_runtime": [
                {
                    "state_name": s.state_name,
                    "average_seconds": s.average_seconds,
                    "run_count": s.run_count,
                }
                for s in self.per_state_runtime
            ],
            "retry_count": self.retry_count,
            "recovery_count": self.recovery_count,
            "escalation_count": self.escalation_count,
            "transition_count": self.transition_count,
            "success": self.success,
            "final_confidence": self.final_confidence,
            "recommendation_summary": self.recommendation_summary,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_json_dict(), sort_keys=True)


def _recommendation_summary(trace: ExecutionTrace) -> str | None:
    """Real, non-fabricated -- reads whatever a `complete`/`final_
    recommendation` state's own successful outputs actually contain
    (`concrete_states`'s own default `complete` provider writes a
    `"summary"` output; `final_recommendation` is caller-provided and
    conventionally writes `"recommendation"`), never guesses. `None`
    when neither is present."""
    for record in reversed(trace.execution_records):
        if (
            record.state_name == _COMPLETE_STATE_NAME
            and record.success
            and "summary" in record.outputs
        ):
            return str(record.outputs["summary"])
    for record in reversed(trace.execution_records):
        if (
            record.state_name == _FINAL_RECOMMENDATION_STATE_NAME
            and record.success
            and "recommendation" in record.outputs
        ):
            return str(record.outputs["recommendation"])
    return None


def build_execution_report(
    trace: ExecutionTrace,
    *,
    workflow_id: str | None = None,
    plan_version: str | None = None,
) -> GraphExecutionReport:
    """Milestone 63. The one constructor every caller should use."""
    metrics = compute_metrics((trace,))
    retry_count = sum(1 for a in trace.recovery_attempts if a.kind == "retry")
    escalation_count = sum(1 for a in trace.recovery_attempts if a.kind == "escalate")
    return GraphExecutionReport(
        run_id=trace.run_id,
        workflow_id=workflow_id,
        graph_version=trace.graph_version,
        plan_version=plan_version,
        total_runtime_seconds=trace.execution_time_seconds(),
        per_state_runtime=metrics.node_runtime,
        retry_count=retry_count,
        recovery_count=len(trace.recovery_attempts),
        escalation_count=escalation_count,
        transition_count=len(trace.state_history),
        success=trace.final_run_state == "completed",
        final_confidence=trace.final_confidence,
        recommendation_summary=_recommendation_summary(trace),
    )
