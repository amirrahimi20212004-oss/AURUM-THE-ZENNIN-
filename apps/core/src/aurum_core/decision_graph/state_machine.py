"""`RunState`/`StateMachine` (`docs/81` §8, "State Machine") -- the
seven required run-level statuses (`pending`/`running`/`completed`/
`failed`/`recovered`/`escalated`/`cancelled`), and the append-only
sequence of `TransitionRecord`s a real run produces: state
transitions, timestamps, execution duration, retry count -- the
milestone's own required "Persist" list, held here as an immutable,
in-memory value (persistence to a real store is a caller concern
outside this schema-less package's own scope, mirroring `aurum_core.
knowledge_graph_engine.temporal.TemporalGraph`'s identical "the value
is the durable record, storage is the caller's problem" precedent).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, get_args

RunState = Literal[
    "pending", "running", "completed", "failed", "recovered", "escalated", "cancelled"
]
ALL_RUN_STATES: frozenset[str] = frozenset(get_args(RunState))

_TERMINAL_STATES: frozenset[str] = frozenset(
    {"completed", "failed", "escalated", "cancelled"}
)
"""`failed` is terminal only in the sense that a run's own `StateMachine`
does not have to leave it -- `recovery.py`'s own ladder is what decides
whether a failure actually resolves to `recovered` or `escalated`; a
`StateMachine` alone permits both `failed -> recovered` and `failed ->
escalated`, so `failed` is listed here for `is_terminal` purposes only
(a caller checking "is this run still doing anything" should treat
`failed` as still-in-progress until a further transition is recorded),
never excluded from `_LEGAL_TRANSITIONS`'s own outgoing edges."""

_LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "pending": frozenset({"running", "cancelled"}),
    "running": frozenset({"running", "completed", "failed", "cancelled"}),
    "failed": frozenset({"recovered", "running", "escalated", "cancelled"}),
    "recovered": frozenset({"running", "cancelled"}),
    "completed": frozenset(),
    "escalated": frozenset(),
    "cancelled": frozenset(),
}
"""`failed -> running` (direct, without passing through `recovered`)
covers a caller-declared `TransitionRule` that routes a failure
straight to a *different* regular state, bypassing the recovery ladder
entirely (`engine._route_after_failure`'s own final branch) -- the run
resumes normally, but was never "recovered" in the retry-the-same-
state sense `recovered` otherwise means."""


class IllegalRunTransitionError(ValueError):
    """Raised when a caller-requested run-state transition is not
    legal from the run's own current state -- "nothing may skip
    stages," enforced here, not merely documented."""


def is_terminal(state: RunState) -> bool:
    return state in _TERMINAL_STATES


def assert_legal_run_transition(current: RunState, target: RunState) -> None:
    if target not in _LEGAL_TRANSITIONS[current]:
        raise IllegalRunTransitionError(
            f"illegal run-state transition: {current!r} -> {target!r} is not "
            f"permitted (legal next states: "
            f"{sorted(_LEGAL_TRANSITIONS[current]) or 'none -- terminal'})"
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class TransitionRecord:
    """`docs/81` §8. One recorded transition. `state_name` is the
    graph state (e.g. `"data_validation"`) this transition concerns --
    `None` for a pure run-level transition not tied to any one state
    (e.g. the initial `pending -> running`). `duration_seconds` is the
    time spent in `from_state` before this transition fired -- `None`
    when there is nothing meaningful to measure (the very first
    transition out of `pending`). `retry_count` is this state's own
    cumulative retry count as of this transition."""

    from_state: RunState
    to_state: RunState
    state_name: str | None
    at: datetime
    duration_seconds: float | None
    retry_count: int = 0


def transition_record_sort_key(record: TransitionRecord) -> tuple[datetime, str]:
    """`docs/81` §8. Canonical order: `at` then `to_state`."""
    return (record.at, record.to_state)


@dataclass(frozen=True, slots=True, kw_only=True)
class StateMachine:
    """`docs/81` §8. The full, immutable, append-only transition
    history of one run. `current` is always the `to_state` of the most
    recent record, or `"pending"` for a brand-new machine with no
    records yet -- a `StateMachine` never needs a separate "current
    status" field, the same "current = latest event" discipline every
    schema-owning module in this platform already follows for its own
    persisted entities."""

    records: tuple[TransitionRecord, ...] = ()

    @property
    def current(self) -> RunState:
        if not self.records:
            return "pending"
        return self.records[-1].to_state

    def transition(
        self,
        *,
        to: RunState,
        state_name: str | None,
        at: datetime,
        duration_seconds: float | None,
        retry_count: int = 0,
    ) -> "StateMachine":
        """`docs/81` §8. A new `StateMachine` with one more
        `TransitionRecord` appended -- `self` is untouched. Raises
        `IllegalRunTransitionError` for an illegal transition."""
        assert_legal_run_transition(self.current, to)
        record = TransitionRecord(
            from_state=self.current,
            to_state=to,
            state_name=state_name,
            at=at,
            duration_seconds=duration_seconds,
            retry_count=retry_count,
        )
        return StateMachine(records=(*self.records, record))

    def retry_count_for(self, state_name: str) -> int:
        """`docs/81` §8. The most recently recorded retry count for
        `state_name` -- `0` if it was never retried (or never
        recorded at all)."""
        matching = tuple(
            r.retry_count for r in self.records if r.state_name == state_name
        )
        return matching[-1] if matching else 0
