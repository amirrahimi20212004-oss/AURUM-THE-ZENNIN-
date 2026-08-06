"""`ExecutionTrace` (`docs/81` §10, "Execution Trace", ADR-0065)."""

import json
from datetime import UTC, datetime, timedelta

import pytest

from aurum_core.decision_graph.state_machine import TransitionRecord
from aurum_core.decision_graph.trace import (
    DecisionTraceEntry,
    ExecutionError,
    ExecutionTrace,
    RecoveryAttempt,
    StateExecutionRecord,
    VerificationSnapshot,
)
from aurum_core.decision_graph.verification import VerificationCheckResult

_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _trace(**overrides: object) -> ExecutionTrace:
    defaults: dict[str, object] = {
        "run_id": "run-1",
        "graph_version": "v1",
        "final_run_state": "completed",
        "state_history": (),
        "started_at": _NOW,
        "completed_at": _NOW + timedelta(seconds=10),
        "metrics": {},
    }
    defaults.update(overrides)
    return ExecutionTrace(**defaults)  # type: ignore[arg-type]


def test_execution_time_seconds_when_completed() -> None:
    trace = _trace()
    assert trace.execution_time_seconds() == 10.0


def test_execution_time_seconds_is_none_while_incomplete() -> None:
    trace = _trace(completed_at=None)
    assert trace.execution_time_seconds() is None


# --- the milestone's own required field list, verbatim ---------------------------------------


def test_trace_has_run_id() -> None:
    assert _trace(run_id="run-42").run_id == "run-42"


def test_trace_has_graph_version() -> None:
    assert _trace(graph_version="v9").graph_version == "v9"


def test_trace_has_state_history() -> None:
    record = TransitionRecord(
        from_state="pending",
        to_state="running",
        state_name=None,
        at=_NOW,
        duration_seconds=None,
    )
    assert _trace(state_history=(record,)).state_history == (record,)


def test_trace_has_errors() -> None:
    error = ExecutionError(state_name="x", message="boom", at=_NOW)
    assert _trace(errors=(error,)).errors == (error,)


def test_trace_has_recovery_attempts() -> None:
    attempt = RecoveryAttempt(
        state_name="x", kind="retry", attempt_number=1, succeeded=True, at=_NOW
    )
    assert _trace(recovery_attempts=(attempt,)).recovery_attempts == (attempt,)


def test_trace_has_metrics() -> None:
    assert _trace(metrics={"a": 1}).metrics == {"a": 1}


def test_trace_has_decision_trace() -> None:
    entry = DecisionTraceEntry(
        state_name="x", outcome_kind="success", next_state_name="y", at=_NOW
    )
    assert _trace(decision_trace=(entry,)).decision_trace == (entry,)


def test_trace_has_final_confidence() -> None:
    assert _trace(final_confidence=0.75).final_confidence == 0.75


def test_trace_final_confidence_defaults_to_none() -> None:
    assert _trace().final_confidence is None


# --- Milestone 63: execution_records / verification_reports -----------------------------------


def test_trace_has_execution_records() -> None:
    record = StateExecutionRecord(
        state_name="x",
        inputs={"a": 1},
        outputs={"b": 2},
        metrics={},
        success=True,
        at=_NOW,
    )
    assert _trace(execution_records=(record,)).execution_records == (record,)


def test_trace_execution_records_default_to_empty() -> None:
    assert _trace().execution_records == ()


def test_trace_has_verification_reports() -> None:
    snapshot = VerificationSnapshot(
        state_name="x",
        results=(VerificationCheckResult(name="freshness", passed=True, detail="ok"),),
        at=_NOW,
    )
    assert _trace(verification_reports=(snapshot,)).verification_reports == (snapshot,)


def test_trace_verification_reports_default_to_empty() -> None:
    assert _trace().verification_reports == ()


def test_verification_snapshot_passed_true_when_every_check_passes() -> None:
    snapshot = VerificationSnapshot(
        state_name="x",
        results=(
            VerificationCheckResult(name="a", passed=True, detail="ok"),
            VerificationCheckResult(name="b", passed=True, detail="ok"),
        ),
        at=_NOW,
    )
    assert snapshot.passed is True


def test_verification_snapshot_passed_false_when_any_check_fails() -> None:
    snapshot = VerificationSnapshot(
        state_name="x",
        results=(
            VerificationCheckResult(name="a", passed=True, detail="ok"),
            VerificationCheckResult(name="b", passed=False, detail="stale"),
        ),
        at=_NOW,
    )
    assert snapshot.passed is False


# --- to_json_dict / to_json ("Export as JSON") ------------------------------------------------


def test_to_json_dict_contains_every_named_field() -> None:
    d = _trace().to_json_dict()
    for key in (
        "run_id",
        "graph_version",
        "final_run_state",
        "state_history",
        "started_at",
        "completed_at",
        "execution_time_seconds",
        "errors",
        "recovery_attempts",
        "metrics",
        "decision_trace",
        "final_confidence",
        "execution_records",
        "verification_reports",
    ):
        assert key in d


def test_to_json_exports_valid_json() -> None:
    parsed = json.loads(_trace().to_json())
    assert parsed["run_id"] == "run-1"


def test_to_json_is_deterministic() -> None:
    trace = _trace()
    assert trace.to_json() == trace.to_json()


def test_to_json_renders_timestamps_as_iso_strings() -> None:
    d = _trace().to_json_dict()
    assert isinstance(d["started_at"], str)
    assert "2026-01-01" in d["started_at"]


def test_to_json_completed_at_null_while_incomplete() -> None:
    d = _trace(completed_at=None).to_json_dict()
    assert d["completed_at"] is None


def test_to_json_includes_nested_state_history_entries() -> None:
    record = TransitionRecord(
        from_state="pending",
        to_state="running",
        state_name="x",
        at=_NOW,
        duration_seconds=1.5,
    )
    d = _trace(state_history=(record,)).to_json_dict()
    assert d["state_history"] == [
        {
            "from_state": "pending",
            "to_state": "running",
            "state_name": "x",
            "at": _NOW.isoformat(),
            "duration_seconds": 1.5,
            "retry_count": 0,
        }
    ]


def test_to_json_includes_nested_errors() -> None:
    error = ExecutionError(state_name="x", message="boom", at=_NOW)
    d = _trace(errors=(error,)).to_json_dict()
    assert d["errors"] == [
        {"state_name": "x", "message": "boom", "at": _NOW.isoformat()}
    ]


def test_to_json_includes_nested_recovery_attempts() -> None:
    attempt = RecoveryAttempt(
        state_name="x", kind="retry", attempt_number=1, succeeded=True, at=_NOW
    )
    d = _trace(recovery_attempts=(attempt,)).to_json_dict()
    assert d["recovery_attempts"] == [
        {
            "state_name": "x",
            "kind": "retry",
            "attempt_number": 1,
            "succeeded": True,
            "at": _NOW.isoformat(),
        }
    ]


def test_to_json_includes_nested_decision_trace() -> None:
    entry = DecisionTraceEntry(
        state_name="x", outcome_kind="success", next_state_name="y", at=_NOW
    )
    d = _trace(decision_trace=(entry,)).to_json_dict()
    assert d["decision_trace"] == [
        {
            "state_name": "x",
            "outcome_kind": "success",
            "next_state_name": "y",
            "at": _NOW.isoformat(),
        }
    ]


def test_to_json_includes_nested_execution_records() -> None:
    record = StateExecutionRecord(
        state_name="x",
        inputs={"a": 1},
        outputs={"b": 2},
        metrics={},
        success=True,
        at=_NOW,
    )
    d = _trace(execution_records=(record,)).to_json_dict()
    assert d["execution_records"] == [
        {
            "state_name": "x",
            "inputs": {"a": 1},
            "outputs": {"b": 2},
            "metrics": {},
            "success": True,
            "at": _NOW.isoformat(),
        }
    ]


def test_to_json_includes_nested_verification_reports() -> None:
    snapshot = VerificationSnapshot(
        state_name="x",
        results=(VerificationCheckResult(name="freshness", passed=True, detail="ok"),),
        at=_NOW,
    )
    d = _trace(verification_reports=(snapshot,)).to_json_dict()
    assert d["verification_reports"] == [
        {
            "state_name": "x",
            "passed": True,
            "results": [{"name": "freshness", "passed": True, "detail": "ok"}],
            "at": _NOW.isoformat(),
        }
    ]


# --- immutability, equality --------------------------------------------------------------------


def test_trace_is_frozen() -> None:
    trace = _trace()
    with pytest.raises(AttributeError):
        trace.run_id = "z"  # type: ignore[misc]


def test_trace_equality_is_structural() -> None:
    assert _trace() == _trace()


def test_execution_error_is_frozen() -> None:
    error = ExecutionError(state_name="x", message="boom", at=_NOW)
    with pytest.raises(AttributeError):
        error.message = "z"  # type: ignore[misc]


def test_recovery_attempt_is_frozen() -> None:
    attempt = RecoveryAttempt(
        state_name="x", kind="retry", attempt_number=1, succeeded=True, at=_NOW
    )
    with pytest.raises(AttributeError):
        attempt.kind = "escalate"  # type: ignore[misc]


def test_decision_trace_entry_is_frozen() -> None:
    entry = DecisionTraceEntry(
        state_name="x", outcome_kind="success", next_state_name="y", at=_NOW
    )
    with pytest.raises(AttributeError):
        entry.outcome_kind = "failure"  # type: ignore[misc]


def test_state_execution_record_is_frozen() -> None:
    record = StateExecutionRecord(
        state_name="x", inputs={}, outputs={}, metrics={}, success=True, at=_NOW
    )
    with pytest.raises(AttributeError):
        record.success = False  # type: ignore[misc]


def test_verification_snapshot_is_frozen() -> None:
    snapshot = VerificationSnapshot(state_name="x", results=(), at=_NOW)
    with pytest.raises(AttributeError):
        snapshot.state_name = "y"  # type: ignore[misc]
