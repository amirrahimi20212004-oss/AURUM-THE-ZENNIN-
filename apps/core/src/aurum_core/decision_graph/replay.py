"""`replay_trace` (Milestone 63, `docs/82` "Replay Engine") -- a
deterministic, read-only reconstruction of an entire graph execution
from an already-produced `ExecutionTrace` alone. **Never executes a
`StateHandler`, never reads the clock, never consults a `NodeRegistry`
or `TransitionTable`** -- every fact `replay_trace` reports was already
recorded by `engine.run_graph` itself; this module only re-presents it
in one deterministic, chronological timeline, never re-derives or
re-computes any of it.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from aurum_core.decision_graph.state_machine import RunState
from aurum_core.decision_graph.trace import ExecutionTrace

ReplayEventKind = Literal[
    "transition",
    "transition_reason",
    "retry",
    "recovery",
    "escalation",
    "cancellation",
    "completion",
]
"""One event kind per milestone-named replay category: "State
transitions" (`"transition"`, from `state_history`), "Transition
reasons" (`"transition_reason"`, from `decision_trace`), "Retry
attempts" (`"retry"`, `RecoveryAttempt.kind == "retry"`), "Recovery
attempts" (`"recovery"`, the ladder's other non-retry, non-escalate
steps), "Escalations" (`"escalation"`), "Cancellation"
(`"cancellation"`), "Completion path" (`"completion"`, the run's own
terminal outcome, not the per-state path -- see `ReplayResult.
completion_path` for that)."""

_RECOVERY_KIND_TO_EVENT_KIND: dict[str, ReplayEventKind] = {
    "retry": "retry",
    "alternative_strategy": "recovery",
    "fallback_provider": "recovery",
    "escalate": "escalation",
}

_EVENT_KIND_ORDER: dict[ReplayEventKind, int] = {
    "transition": 0,
    "transition_reason": 1,
    "retry": 2,
    "recovery": 3,
    "escalation": 4,
    "cancellation": 5,
    "completion": 6,
}


@dataclass(frozen=True, slots=True, kw_only=True)
class ReplayEvent:
    """One reconstructed event on the replay timeline -- `state_name`
    is `None` only for a pure run-level event not tied to any one
    state (the initial `pending -> running` transition)."""

    kind: ReplayEventKind
    state_name: str | None
    detail: str
    at: datetime
    duration_seconds: float | None = None


def replay_event_sort_key(event: ReplayEvent) -> tuple[datetime, int, str]:
    """The canonical replay order: `at`, then a fixed kind priority,
    then `state_name` -- deterministic even when many events share the
    identical timestamp, which a fixed test clock makes the common
    case rather than the exception. This is a disclosed convention,
    not a claim of microsecond-precise causal ordering: `engine.
    run_graph` itself already appends every one of these facts in true
    causal order internally, but a replay consumer reading only the
    final `ExecutionTrace` has no way to recover sub-timestamp
    ordering when two real clock reads returned the identical value."""
    return (event.at, _EVENT_KIND_ORDER[event.kind], event.state_name or "")


@dataclass(frozen=True, slots=True, kw_only=True)
class ReplayResult:
    """The complete, deterministic reconstruction of one run."""

    run_id: str
    final_run_state: RunState
    events: tuple[ReplayEvent, ...]
    completion_path: tuple[str, ...]
    total_duration_seconds: float | None

    def events_of_kind(self, kind: ReplayEventKind) -> tuple[ReplayEvent, ...]:
        return tuple(event for event in self.events if event.kind == kind)


def _transition_events(trace: ExecutionTrace) -> list[ReplayEvent]:
    events: list[ReplayEvent] = []
    for record in trace.state_history:
        label = f"{record.state_name}: " if record.state_name is not None else ""
        events.append(
            ReplayEvent(
                kind="transition",
                state_name=record.state_name,
                detail=f"{label}{record.from_state} -> {record.to_state}",
                at=record.at,
                duration_seconds=record.duration_seconds,
            )
        )
    return events


def _transition_reason_and_cancellation_events(
    trace: ExecutionTrace,
) -> list[ReplayEvent]:
    events: list[ReplayEvent] = []
    for entry in trace.decision_trace:
        if entry.outcome_kind == "abort":
            events.append(
                ReplayEvent(
                    kind="cancellation",
                    state_name=entry.state_name,
                    detail=f"{entry.state_name}: run cancelled",
                    at=entry.at,
                )
            )
            continue
        events.append(
            ReplayEvent(
                kind="transition_reason",
                state_name=entry.state_name,
                detail=(
                    f"{entry.state_name}: outcome={entry.outcome_kind!r}, "
                    f"routing to {entry.next_state_name!r}"
                ),
                at=entry.at,
            )
        )
    return events


def _recovery_events(trace: ExecutionTrace) -> list[ReplayEvent]:
    events: list[ReplayEvent] = []
    for attempt in trace.recovery_attempts:
        kind = _RECOVERY_KIND_TO_EVENT_KIND.get(attempt.kind, "recovery")
        resolution = "resolved" if attempt.succeeded else "not resolved"
        events.append(
            ReplayEvent(
                kind=kind,
                state_name=attempt.state_name,
                detail=(
                    f"{attempt.state_name}: {attempt.kind} "
                    f"(attempt {attempt.attempt_number}), {resolution}"
                ),
                at=attempt.at,
            )
        )
    return events


def _completion_event(trace: ExecutionTrace) -> list[ReplayEvent]:
    if trace.final_run_state != "completed" or trace.completed_at is None:
        return []
    return [
        ReplayEvent(
            kind="completion",
            state_name=None,
            detail="run completed successfully",
            at=trace.completed_at,
        )
    ]


def replay_trace(trace: ExecutionTrace) -> ReplayResult:
    """Milestone 63. Reconstructs the full replay timeline purely from
    `trace`'s own already-recorded fields -- read-only, deterministic,
    never executes anything."""
    events = (
        _transition_events(trace)
        + _transition_reason_and_cancellation_events(trace)
        + _recovery_events(trace)
        + _completion_event(trace)
    )
    events.sort(key=replay_event_sort_key)

    completion_path = tuple(record.state_name for record in trace.execution_records)

    return ReplayResult(
        run_id=trace.run_id,
        final_run_state=trace.final_run_state,
        events=tuple(events),
        completion_path=completion_path,
        total_duration_seconds=trace.execution_time_seconds(),
    )
