"""`explain_execution` (Milestone 63, `docs/82` "Explainability
Engine") -- structured, human-readable explanations for why each
state executed, why transitions occurred, why retries happened, why
recovery was triggered, why escalation occurred, and why the final
recommendation was produced. **Consumes an already-produced
`ExecutionTrace` only -- never reruns business logic, never invokes a
`StateHandler`.** Every `reason` string is assembled from real,
already-recorded fields (state names, outcome kinds, recovery-attempt
kinds, real outputs) -- never a template filled with a guess, and
never an LLM.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from aurum_core.decision_graph.context import JsonValue
from aurum_core.decision_graph.trace import ExecutionTrace

ExplanationCategory = Literal[
    "state_execution",
    "transition",
    "retry",
    "recovery",
    "escalation",
    "final_recommendation",
]

_CATEGORY_ORDER: dict[ExplanationCategory, int] = {
    "state_execution": 0,
    "transition": 1,
    "retry": 2,
    "recovery": 3,
    "escalation": 4,
    "final_recommendation": 5,
}

_FINAL_RECOMMENDATION_STATE_NAMES = ("final_recommendation", "complete")
"""The two milestone-named states (`docs/81` §3) whose own successful
outputs this module treats as the source of "why the final
recommendation was produced" -- the last of the two to have actually
succeeded, since `complete` runs after `final_recommendation` on the
milestone's own happy path."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ExplanationEntry:
    category: ExplanationCategory
    state_name: str | None
    reason: str
    at: datetime


def explanation_entry_sort_key(
    entry: ExplanationEntry,
) -> tuple[datetime, int, str]:
    return (entry.at, _CATEGORY_ORDER[entry.category], entry.state_name or "")


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphExplanation:
    """The complete, structured explanation for one run."""

    run_id: str
    entries: tuple[ExplanationEntry, ...]
    summary: str

    def entries_of(self, category: ExplanationCategory) -> tuple[ExplanationEntry, ...]:
        return tuple(entry for entry in self.entries if entry.category == category)


def _format_items(mapping: Mapping[str, JsonValue]) -> str:
    """`key=value` pairs, sorted by key -- real values, never just the
    key names (`sorted(a_dict)` alone would silently drop every
    value)."""
    return ", ".join(f"{key}={mapping[key]!r}" for key in sorted(mapping))


def _state_execution_entries(trace: ExecutionTrace) -> list[ExplanationEntry]:
    entries = []
    for record in trace.execution_records:
        outcome_word = "succeeded" if record.success else "failed"
        reason = f"'{record.state_name}' executed and {outcome_word}"
        if record.inputs:
            reason += f", given input(s) {_format_items(record.inputs)}"
        if record.success and record.outputs:
            reason += f", producing output(s) {_format_items(record.outputs)}"
        entries.append(
            ExplanationEntry(
                category="state_execution",
                state_name=record.state_name,
                reason=reason,
                at=record.at,
            )
        )
    return entries


def _transition_entries(trace: ExecutionTrace) -> list[ExplanationEntry]:
    entries = []
    for entry in trace.decision_trace:
        if entry.outcome_kind == "abort":
            continue
        reason = (
            f"'{entry.state_name}' transitioned to '{entry.next_state_name}' "
            f"because its own outcome was {entry.outcome_kind!r}"
        )
        entries.append(
            ExplanationEntry(
                category="transition",
                state_name=entry.state_name,
                reason=reason,
                at=entry.at,
            )
        )
    return entries


def _recovery_entries(trace: ExecutionTrace) -> list[ExplanationEntry]:
    entries = []
    for attempt in trace.recovery_attempts:
        if attempt.kind == "retry":
            category: ExplanationCategory = "retry"
            reason = (
                f"'{attempt.state_name}' was retried (attempt "
                f"{attempt.attempt_number}) after a failure, per the "
                "deterministic recovery ladder"
            )
        elif attempt.kind == "escalate":
            category = "escalation"
            reason = (
                f"'{attempt.state_name}' escalated because the recovery "
                f"ladder was exhausted at attempt {attempt.attempt_number}"
            )
        else:
            category = "recovery"
            reason = (
                f"'{attempt.state_name}' moved to the {attempt.kind!r} step "
                f"(attempt {attempt.attempt_number}) of the deterministic "
                "recovery ladder"
            )
        entries.append(
            ExplanationEntry(
                category=category,
                state_name=attempt.state_name,
                reason=reason,
                at=attempt.at,
            )
        )
    return entries


def _final_recommendation_entry(trace: ExecutionTrace) -> ExplanationEntry | None:
    candidates = [
        record
        for record in trace.execution_records
        if record.state_name in _FINAL_RECOMMENDATION_STATE_NAMES and record.success
    ]
    if not candidates:
        return None
    record = candidates[-1]
    confidence_part = (
        f" with final confidence {trace.final_confidence}"
        if trace.final_confidence is not None
        else ""
    )
    reason = (
        f"the final recommendation was produced by '{record.state_name}'"
        f"{confidence_part}, based on output(s) {_format_items(record.outputs)}"
    )
    return ExplanationEntry(
        category="final_recommendation",
        state_name=record.state_name,
        reason=reason,
        at=record.at,
    )


def _build_summary(trace: ExecutionTrace) -> str:
    state_count = len(trace.execution_records)
    retry_count = sum(1 for a in trace.recovery_attempts if a.kind == "retry")
    recovery_count = len(trace.recovery_attempts)
    escalation_count = sum(1 for a in trace.recovery_attempts if a.kind == "escalate")

    parts = [
        f"Run {trace.run_id} reached final state {trace.final_run_state!r} "
        f"after {state_count} state invocation(s)."
    ]
    if recovery_count:
        parts.append(
            f"{recovery_count} recovery attempt(s) occurred "
            f"({retry_count} retry/retries, {escalation_count} escalation(s))."
        )
    if trace.final_confidence is not None:
        parts.append(f"Final confidence: {trace.final_confidence}.")
    return " ".join(parts)


def explain_execution(trace: ExecutionTrace) -> GraphExplanation:
    """Milestone 63. Builds the complete, structured explanation for
    `trace` -- pure derivation, no re-execution, no LLM."""
    entries = (
        _state_execution_entries(trace)
        + _transition_entries(trace)
        + _recovery_entries(trace)
    )
    final_entry = _final_recommendation_entry(trace)
    if final_entry is not None:
        entries.append(final_entry)
    entries.sort(key=explanation_entry_sort_key)

    return GraphExplanation(
        run_id=trace.run_id,
        entries=tuple(entries),
        summary=_build_summary(trace),
    )
