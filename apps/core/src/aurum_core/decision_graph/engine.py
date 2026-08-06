"""`run_graph` (`docs/81` §15) -- the top-level entry point: given a
frozen `ExecutionPlan`, a `NodeRegistry`, a `TransitionTable`, a
`RecoveryPolicy`, and an initial `ExecutionContext`, actually runs the
graph -- invoking each state's own registered handler, resolving the
next state via `transitions` ("all transitions must be controlled by
the graph"), applying `recovery_policy`'s deterministic ladder on
failure, running `VerificationCheck`s before the configured
verification gate, and recording everything into one `ExecutionTrace`.

**Reads the real clock by design** (`clock`, injectable for tests) --
the one place in this package that legitimately does, since it is the
thing actually driving real handlers in real wall-clock time. The same
"an execution entry point reads real time, pure computation never
does" distinction the platform draws throughout (mirrors `research_
scheduler.run_once()`'s own precedent) -- every *other* module in this
package takes `at`/timestamps as an explicit argument.

**"Recover"/"Escalate" are engine-native, not looked up in the
registry.** `recovery.next_recovery_step` is this package's own
deterministic ladder -- letting a *pluggable* handler override it would
undermine the "no infinite loops" structural guarantee the framework
itself promises, so the engine drives the ladder directly. Their
`StateDefinition`s still exist in a real plan purely so they carry
real, inspectable metadata (`docs/81` §5's own requirement applies to
them too) -- see `states/concrete.py`.

**Milestone 63**: every state invocation (including a missing-inputs
synthetic failure) now also appends a `trace.StateExecutionRecord`
(the real declared inputs actually present in context, plus the real
outputs/metrics the handler's own `StateOutcome` produced), and every
verification pass appends a `trace.VerificationSnapshot` -- both purely
additive to `ExecutionTrace`, powering Decision Provenance/Replay/
Explainability without changing `run_graph`'s own signature or any
pre-existing field's meaning.
"""

from collections.abc import Callable, Sequence
from datetime import UTC, datetime

from aurum_core.decision_graph.context import ExecutionContext
from aurum_core.decision_graph.outcomes import build_failure_outcome
from aurum_core.decision_graph.plan import ExecutionPlan
from aurum_core.decision_graph.recovery import RecoveryPolicy, next_recovery_step
from aurum_core.decision_graph.registry import NodeRegistry
from aurum_core.decision_graph.state_machine import StateMachine
from aurum_core.decision_graph.trace import (
    DecisionTraceEntry,
    ExecutionError,
    ExecutionTrace,
    RecoveryAttempt,
    StateExecutionRecord,
    VerificationSnapshot,
)
from aurum_core.decision_graph.transitions import TransitionTable
from aurum_core.decision_graph.verification import VerificationCheck, run_verification

COMPLETE_SENTINEL = "__complete__"
"""The one reserved `next_state` target a `TransitionTable`'s own
terminal state's success rule points to -- e.g. `TransitionRule(
state="complete", kind="success", next_state=COMPLETE_SENTINEL)`. The
engine recognizes it directly rather than looking up a `StateDefinition`
named `"__complete__"`, and transitions the run to `"completed"`."""

_RESERVED_FAILURE_TARGETS = ("recover", "escalate", "abort")
"""`docs/81` §3's own three failure-state names are reserved and
engine-native, **regardless of how a failure routes to one** -- both
the implicit default (no `TransitionRule` at all for a given failure)
and an explicit `TransitionRule(..., next_state="recover")` (`docs/81`
§7's own worked example, "Validation failed -> Recover") must mean the
identical thing. Treating `"recover"` as just another registered state
name to look up via `NodeRegistry.get` the moment a rule points there
explicitly -- while treating it as the deterministic ladder the rest
of the time -- would be a real inconsistency, not two valid designs;
this dispatch is the single place that inconsistency is avoided."""


class UnknownStateError(LookupError):
    """Raised when the current state name resolves to no
    `StateDefinition` in the plan -- a gap between `transitions` and
    `plan` is a configuration error, never silently skipped."""


class GraphExecutionError(RuntimeError):
    """Raised only for a genuine engine-level defect the caller must
    fix before re-running -- e.g. `max_transitions` exceeded, meaning
    the supplied `TransitionTable` has a real cycle the recovery
    ladder alone cannot resolve. Never raised for an ordinary state
    failure, which is always routed through the graph itself, per
    "transition to Recover" -- never an exception."""


def _default_clock() -> datetime:
    return datetime.now(UTC)


def _apply_recovery(
    *,
    failed_state: str,
    recovery_policy: RecoveryPolicy,
    recovery_attempts_by_state: dict[str, int],
    recovery_log: list[RecoveryAttempt],
    machine: StateMachine,
    clock: Callable[[], datetime],
) -> tuple[str, StateMachine]:
    """`docs/81` §9. Consults the deterministic recovery ladder for
    `failed_state`, records one `RecoveryAttempt`, and returns
    `(next_state_name, updated_machine)`: `failed_state` itself again
    with the run-state now `recovered`/`running` (a further attempt),
    or `failed_state` unchanged with the run-state now `escalated`
    (ladder exhausted)."""
    attempts_so_far = recovery_attempts_by_state.get(failed_state, 0)
    step = next_recovery_step(attempts_so_far=attempts_so_far, policy=recovery_policy)
    recovery_attempts_by_state[failed_state] = step.attempt_number
    at = clock()

    if step.kind == "escalate":
        recovery_log.append(
            RecoveryAttempt(
                state_name=failed_state,
                kind=step.kind,
                attempt_number=step.attempt_number,
                succeeded=False,
                at=at,
            )
        )
        machine = machine.transition(
            to="escalated", state_name=failed_state, at=at, duration_seconds=None
        )
        return failed_state, machine

    recovery_log.append(
        RecoveryAttempt(
            state_name=failed_state,
            kind=step.kind,
            attempt_number=step.attempt_number,
            succeeded=True,
            at=at,
        )
    )
    machine = machine.transition(
        to="recovered",
        state_name=failed_state,
        at=at,
        duration_seconds=None,
        retry_count=step.attempt_number,
    )
    machine = machine.transition(
        to="running",
        state_name=failed_state,
        at=at,
        duration_seconds=None,
        retry_count=step.attempt_number,
    )
    return failed_state, machine


def _route_after_failure(
    *,
    failed_state: str,
    target: str,
    recovery_policy: RecoveryPolicy,
    recovery_attempts_by_state: dict[str, int],
    recovery_log: list[RecoveryAttempt],
    machine: StateMachine,
    clock: Callable[[], datetime],
) -> tuple[str, StateMachine]:
    """`docs/81` §3/§7/§9. The single place a resolved failure
    `target` (whether from an explicit `TransitionRule` or the
    implicit "no rule at all" default) is dispatched: `"recover"`
    drives the deterministic ladder (`_apply_recovery`); `"escalate"`
    transitions the run straight to `escalated`, skipping the ladder
    entirely (a caller-declared non-recoverable failure); `"abort"`
    transitions the run straight to `cancelled`; anything else is a
    plain next state name, returned unchanged for the main loop to
    resume at."""
    if target == "recover":
        return _apply_recovery(
            failed_state=failed_state,
            recovery_policy=recovery_policy,
            recovery_attempts_by_state=recovery_attempts_by_state,
            recovery_log=recovery_log,
            machine=machine,
            clock=clock,
        )
    if target == "escalate":
        machine = machine.transition(
            to="escalated", state_name=failed_state, at=clock(), duration_seconds=None
        )
        return failed_state, machine
    if target == "abort":
        machine = machine.transition(
            to="cancelled", state_name=failed_state, at=clock(), duration_seconds=None
        )
        return failed_state, machine
    # A plain next state name: the run resumes normally at `target`, so the
    # run-state must return to "running" here -- the recovery ladder was
    # never consulted (a caller-declared rule bypassed it entirely), but the
    # run itself is not "recovered" in that sense either; it simply moves on.
    machine = machine.transition(
        to="running", state_name=failed_state, at=clock(), duration_seconds=None
    )
    return target, machine


def run_graph(
    *,
    plan: ExecutionPlan,
    registry: NodeRegistry,
    transitions: TransitionTable,
    recovery_policy: RecoveryPolicy,
    initial_context: ExecutionContext,
    run_id: str,
    graph_version: str,
    clock: Callable[[], datetime] = _default_clock,
    is_cancelled: Callable[[], bool] = lambda: False,
    verification_checks: Sequence[VerificationCheck] = (),
    verify_before_state: str | None = "final_recommendation",
    max_transitions: int = 1000,
) -> ExecutionTrace:
    """`docs/81` §15. Runs `plan` end to end, returning the complete
    `ExecutionTrace`."""
    if not run_id.strip():
        raise ValueError("run_id must not be empty")
    if not graph_version.strip():
        raise ValueError("graph_version must not be empty")

    started_at = clock()
    machine = StateMachine().transition(
        to="running", state_name=None, at=started_at, duration_seconds=None
    )
    context = initial_context
    current_name = plan.states[0].name

    errors: list[ExecutionError] = []
    recovery_log: list[RecoveryAttempt] = []
    decision_log: list[DecisionTraceEntry] = []
    recovery_attempts_by_state: dict[str, int] = {}
    execution_records: list[StateExecutionRecord] = []
    verification_log: list[VerificationSnapshot] = []

    transitions_taken = 0
    while machine.current not in ("completed", "escalated", "cancelled"):
        transitions_taken += 1
        if transitions_taken > max_transitions:
            raise GraphExecutionError(
                f"exceeded max_transitions={max_transitions} without reaching a "
                "terminal state -- the supplied TransitionTable likely has an "
                "unresolvable cycle"
            )

        if is_cancelled():
            at = clock()
            machine = machine.transition(
                to="cancelled", state_name=current_name, at=at, duration_seconds=None
            )
            decision_log.append(
                DecisionTraceEntry(
                    state_name=current_name,
                    outcome_kind="abort",
                    next_state_name="cancelled",
                    at=at,
                )
            )
            break

        if (
            verify_before_state is not None
            and current_name == verify_before_state
            and verification_checks
        ):
            report = run_verification(context, verification_checks)
            at = clock()
            verification_log.append(
                VerificationSnapshot(
                    state_name=current_name, results=report.results, at=at
                )
            )
            if not report.passed:
                for failure in report.failures():
                    errors.append(
                        ExecutionError(
                            state_name=current_name, message=failure.detail, at=at
                        )
                    )
                decision_log.append(
                    DecisionTraceEntry(
                        state_name=current_name,
                        outcome_kind="verification_failed",
                        next_state_name="recover",
                        at=at,
                    )
                )
                machine = machine.transition(
                    to="failed", state_name=current_name, at=at, duration_seconds=None
                )
                # "If verification fails: never continue. Transition to Recover" --
                # unconditional, per the milestone's own words; never consults
                # `transitions` the way an ordinary state failure does below.
                current_name, machine = _route_after_failure(
                    failed_state=current_name,
                    target="recover",
                    recovery_policy=recovery_policy,
                    recovery_attempts_by_state=recovery_attempts_by_state,
                    recovery_log=recovery_log,
                    machine=machine,
                    clock=clock,
                )
                continue

        state_def = plan.state_by_name(current_name)
        if state_def is None:
            raise UnknownStateError(f"plan has no state named {current_name!r}")
        handler = registry.get(current_name)

        missing_inputs = tuple(
            name for name in state_def.inputs if not context.has(name)
        )
        state_started = clock()
        if missing_inputs:
            outcome = build_failure_outcome(
                error=f"missing required input(s): {', '.join(missing_inputs)}"
            )
        else:
            outcome = handler(context)
        state_completed = clock()
        duration = (state_completed - state_started).total_seconds()

        observed_inputs = {
            name: context.get(name) for name in state_def.inputs if context.has(name)
        }
        execution_records.append(
            StateExecutionRecord(
                state_name=current_name,
                inputs=observed_inputs,
                outputs=outcome.outputs,
                metrics=outcome.metrics,
                success=outcome.success,
                at=state_completed,
            )
        )

        if outcome.success:
            context = context.with_values(outcome.outputs)
            machine = machine.transition(
                to="running",
                state_name=current_name,
                at=state_completed,
                duration_seconds=duration,
                retry_count=machine.retry_count_for(current_name),
            )
            next_name = transitions.next_state(state=current_name, kind="success")
            decision_log.append(
                DecisionTraceEntry(
                    state_name=current_name,
                    outcome_kind="success",
                    next_state_name=next_name,
                    at=state_completed,
                )
            )
            if next_name == COMPLETE_SENTINEL:
                machine = machine.transition(
                    to="completed",
                    state_name=current_name,
                    at=state_completed,
                    duration_seconds=0.0,
                )
                break
            current_name = next_name
        else:
            errors.append(
                ExecutionError(
                    state_name=current_name,
                    message=outcome.error or "unknown error",
                    at=state_completed,
                )
            )
            machine = machine.transition(
                to="failed",
                state_name=current_name,
                at=state_completed,
                duration_seconds=duration,
                retry_count=machine.retry_count_for(current_name),
            )
            if transitions.has_rule(state=current_name, kind="failure"):
                target = transitions.next_state(state=current_name, kind="failure")
            else:
                target = "recover"
            decision_log.append(
                DecisionTraceEntry(
                    state_name=current_name,
                    outcome_kind="failure",
                    next_state_name=target,
                    at=state_completed,
                )
            )
            current_name, machine = _route_after_failure(
                failed_state=current_name,
                target=target,
                recovery_policy=recovery_policy,
                recovery_attempts_by_state=recovery_attempts_by_state,
                recovery_log=recovery_log,
                machine=machine,
                clock=clock,
            )

    completed_at = clock()
    final_confidence_raw = context.get_or("final_confidence", None)
    final_confidence: float | None
    if isinstance(final_confidence_raw, bool) or not isinstance(
        final_confidence_raw, (int, float)
    ):
        final_confidence = None
    else:
        final_confidence = float(final_confidence_raw)

    return ExecutionTrace(
        run_id=run_id,
        graph_version=graph_version,
        final_run_state=machine.current,
        state_history=machine.records,
        started_at=started_at,
        completed_at=completed_at,
        errors=tuple(errors),
        recovery_attempts=tuple(recovery_log),
        metrics={},
        decision_trace=tuple(decision_log),
        final_confidence=final_confidence,
        execution_records=tuple(execution_records),
        verification_reports=tuple(verification_log),
    )
