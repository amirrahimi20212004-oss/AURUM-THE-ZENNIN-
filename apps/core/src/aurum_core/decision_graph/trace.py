"""`ExecutionTrace` (`docs/81` §10, "Execution Trace") -- every run
produces one: Run ID, Graph Version, State History, Execution Time,
Errors, Recovery Attempts, Metrics, Decision Trace, Final Confidence
-- the milestone's own required field list, verbatim. `to_json`
satisfies "Export as JSON."

**Milestone 63 addition**: `execution_records`/`verification_reports`
-- real, non-fabricated per-state inputs/outputs and full verification
results (not just failures), captured by `engine.run_graph` itself as
it runs. Neither field changes any pre-existing field's own meaning or
the shape of any value already present in `to_json_dict()`'s output --
both are purely additive keys, and both default to `()` so every
pre-Milestone-63 `ExecutionTrace(...)` construction still type-checks
and behaves identically. These two fields exist specifically to power
Milestone 63's Decision Provenance requirement ("Inputs received /
Outputs produced", "Verification results") with real data rather than
re-deriving it from `decision_trace`/`errors` alone, which never
carried the actual values or the passing verification checks.
"""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from aurum_core.decision_graph.context import JsonValue
from aurum_core.decision_graph.state_machine import RunState, TransitionRecord
from aurum_core.decision_graph.verification import VerificationCheckResult


@dataclass(frozen=True, slots=True, kw_only=True)
class ExecutionError:
    """One recorded failure -- a state's own `StateOutcome.error`, or
    a verification failure, captured with when and where it happened."""

    state_name: str
    message: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RecoveryAttempt:
    """One recorded step of the recovery ladder (`recovery.
    next_recovery_step`'s own output), with whether it actually
    resolved the failure."""

    state_name: str
    kind: str
    attempt_number: int
    succeeded: bool
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionTraceEntry:
    """`docs/81` §10's own "Decision Trace" -- one human-readable
    record of *why* the graph moved from one state to the next: which
    transition rule fired, on what outcome kind."""

    state_name: str
    outcome_kind: str
    next_state_name: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class StateExecutionRecord:
    """Milestone 63. One real record of a state handler actually being
    invoked -- the declared `inputs` this state read from the shared
    `ExecutionContext` (snapshotted immediately before the handler ran)
    and the real `outputs`/`metrics` its own `StateOutcome` produced
    (empty on failure, per `StateOutcome`'s own validated contract).
    Powers Decision Provenance's "Inputs received / Outputs produced"
    requirement with real, non-fabricated values -- this package
    remains schema-less; nothing here is persisted anywhere by this
    package itself."""

    state_name: str
    inputs: Mapping[str, JsonValue]
    outputs: Mapping[str, JsonValue]
    metrics: Mapping[str, JsonValue]
    success: bool
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class VerificationSnapshot:
    """Milestone 63. One real record of a verification pass actually
    running -- every `VerificationCheckResult` the gate produced, not
    merely the failures `errors` already folds in. Powers Decision
    Provenance's "Verification results" requirement completely,
    including passing checks `errors` alone can never reconstruct."""

    state_name: str
    results: tuple[VerificationCheckResult, ...]
    at: datetime

    @property
    def passed(self) -> bool:
        return all(result.passed for result in self.results)


def _iso(value: datetime) -> str:
    return value.isoformat()


@dataclass(frozen=True, slots=True, kw_only=True)
class ExecutionTrace:
    """`docs/81` §10. The complete, reproducible record of one graph
    run."""

    run_id: str
    graph_version: str
    final_run_state: RunState
    state_history: tuple[TransitionRecord, ...]
    started_at: datetime
    completed_at: datetime | None
    errors: tuple[ExecutionError, ...] = ()
    recovery_attempts: tuple[RecoveryAttempt, ...] = ()
    metrics: dict[str, JsonValue]
    decision_trace: tuple[DecisionTraceEntry, ...] = ()
    final_confidence: float | None = None
    execution_records: tuple[StateExecutionRecord, ...] = ()
    verification_reports: tuple[VerificationSnapshot, ...] = ()

    def execution_time_seconds(self) -> float | None:
        """`docs/81` §10's own "Execution Time" -- `None` while the
        run has not yet reached a terminal state."""
        if self.completed_at is None:
            return None
        return (self.completed_at - self.started_at).total_seconds()

    def to_json_dict(self) -> dict[str, JsonValue]:
        """`docs/81` §10. Every field, JSON-safe -- every `datetime`
        rendered as an ISO-8601 string, every nested record flattened
        to a plain dict."""
        return {
            "run_id": self.run_id,
            "graph_version": self.graph_version,
            "final_run_state": self.final_run_state,
            "state_history": [
                {
                    "from_state": record.from_state,
                    "to_state": record.to_state,
                    "state_name": record.state_name,
                    "at": _iso(record.at),
                    "duration_seconds": record.duration_seconds,
                    "retry_count": record.retry_count,
                }
                for record in self.state_history
            ],
            "started_at": _iso(self.started_at),
            "completed_at": _iso(self.completed_at) if self.completed_at else None,
            "execution_time_seconds": self.execution_time_seconds(),
            "errors": [
                {"state_name": e.state_name, "message": e.message, "at": _iso(e.at)}
                for e in self.errors
            ],
            "recovery_attempts": [
                {
                    "state_name": r.state_name,
                    "kind": r.kind,
                    "attempt_number": r.attempt_number,
                    "succeeded": r.succeeded,
                    "at": _iso(r.at),
                }
                for r in self.recovery_attempts
            ],
            "metrics": dict(self.metrics),
            "decision_trace": [
                {
                    "state_name": d.state_name,
                    "outcome_kind": d.outcome_kind,
                    "next_state_name": d.next_state_name,
                    "at": _iso(d.at),
                }
                for d in self.decision_trace
            ],
            "final_confidence": self.final_confidence,
            "execution_records": [
                {
                    "state_name": r.state_name,
                    "inputs": dict(r.inputs),
                    "outputs": dict(r.outputs),
                    "metrics": dict(r.metrics),
                    "success": r.success,
                    "at": _iso(r.at),
                }
                for r in self.execution_records
            ],
            "verification_reports": [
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
                    "at": _iso(snapshot.at),
                }
                for snapshot in self.verification_reports
            ],
        }

    def to_json(self) -> str:
        """`docs/81` §10. "Export as JSON" -- deterministic key
        ordering, so the identical trace always serializes to the
        identical string."""
        return json.dumps(self.to_json_dict(), sort_keys=True)
