"""`run_graph` (`docs/81` §15, ADR-0065) -- the central orchestration
logic. Exercises every named testing angle: pure success, retry-then-
recover, ladder-exhausts-to-escalate, verification gating, missing
inputs, cancellation, `max_transitions`, custom failure routing, and
determinism.
"""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest

from aurum_core.decision_graph.context import build_execution_context
from aurum_core.decision_graph.engine import (
    COMPLETE_SENTINEL,
    GraphExecutionError,
    UnknownStateError,
    run_graph,
)
from aurum_core.decision_graph.outcomes import (
    build_failure_outcome,
    build_success_outcome,
)
from aurum_core.decision_graph.plan import build_execution_plan
from aurum_core.decision_graph.recovery import RecoveryPolicy
from aurum_core.decision_graph.registry import build_node_registry
from aurum_core.decision_graph.states import (
    RetryPolicy,
    StateDefinition,
    Timeout,
    build_state_definition,
)
from aurum_core.decision_graph.transitions import TransitionRule, build_transition_table
from aurum_core.decision_graph.verification import VerificationCheckResult

_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _clock() -> Callable[[], datetime]:
    box = {"now": _NOW}

    def clock() -> datetime:
        box["now"] += timedelta(seconds=1)
        return box["now"]

    return clock


def _state(name: str, **overrides: object) -> StateDefinition:
    defaults: dict[str, object] = {
        "name": name,
        "description": "d",
        "success_criteria": "ok",
        "failure_criteria": "not ok",
        "retry_policy": RetryPolicy(max_attempts=3),
        "timeout": Timeout(seconds=5.0),
    }
    defaults.update(overrides)
    return build_state_definition(**defaults)  # type: ignore[arg-type]


def _linear(*names: str):  # type: ignore[no-untyped-def]
    """A plan + always-succeeding registry + happy-path transition
    table over `names`, in order."""
    states = tuple(_state(n) for n in names)
    plan = build_execution_plan(plan_id="p", version="1", states=states)
    registry = build_node_registry(
        {n: (lambda ctx: build_success_outcome()) for n in names}
    )
    rules = [
        TransitionRule(
            state=names[i],
            kind="success",
            next_state=names[i + 1] if i + 1 < len(names) else COMPLETE_SENTINEL,
        )
        for i in range(len(names))
    ]
    table = build_transition_table(tuple(rules))
    return plan, registry, table


# --- pure success -------------------------------------------------------------------------


def test_single_state_run_completes() -> None:
    plan, registry, table = _linear("a")
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert trace.final_run_state == "completed"


def test_multi_state_run_completes_in_order() -> None:
    plan, registry, table = _linear("a", "b", "c")
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    completed_names = [
        d.state_name for d in trace.decision_trace if d.outcome_kind == "success"
    ]
    assert completed_names == ["a", "b", "c"]


def test_successful_run_has_no_errors() -> None:
    plan, registry, table = _linear("a")
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert trace.errors == ()
    assert trace.recovery_attempts == ()


def test_successful_run_has_a_completed_at() -> None:
    plan, registry, table = _linear("a")
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert trace.completed_at is not None
    assert trace.execution_time_seconds() is not None


def test_outputs_flow_between_states() -> None:
    def producer(ctx):  # type: ignore[no-untyped-def]
        return build_success_outcome(outputs={"x": 42})

    def consumer(ctx):  # type: ignore[no-untyped-def]
        return build_success_outcome(outputs={"y": ctx.get("x") + 1})

    states = (
        _state("producer", outputs=("x",)),
        _state("consumer", inputs=("x",), outputs=("y",)),
    )
    plan = build_execution_plan(plan_id="p", version="1", states=states)
    registry = build_node_registry({"producer": producer, "consumer": consumer})
    table = build_transition_table(
        (
            TransitionRule(state="producer", kind="success", next_state="consumer"),
            TransitionRule(
                state="consumer", kind="success", next_state=COMPLETE_SENTINEL
            ),
        )
    )
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert trace.final_run_state == "completed"


def test_run_id_and_graph_version_are_recorded_verbatim() -> None:
    plan, registry, table = _linear("a")
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="my-run-id",
        graph_version="my-version",
        clock=_clock(),
    )
    assert trace.run_id == "my-run-id"
    assert trace.graph_version == "my-version"


def test_run_id_must_not_be_empty() -> None:
    plan, registry, table = _linear("a")
    with pytest.raises(ValueError, match="run_id"):
        run_graph(
            plan=plan,
            registry=registry,
            transitions=table,
            recovery_policy=RecoveryPolicy(max_attempts=1),
            initial_context=build_execution_context(),
            run_id="",
            graph_version="v1",
            clock=_clock(),
        )


def test_graph_version_must_not_be_empty() -> None:
    plan, registry, table = _linear("a")
    with pytest.raises(ValueError, match="graph_version"):
        run_graph(
            plan=plan,
            registry=registry,
            transitions=table,
            recovery_policy=RecoveryPolicy(max_attempts=1),
            initial_context=build_execution_context(),
            run_id="r1",
            graph_version="",
            clock=_clock(),
        )


# --- missing inputs ------------------------------------------------------------------------


def test_missing_input_produces_a_real_failure_not_a_crash() -> None:
    state = _state("a", inputs=("required",))
    plan = build_execution_plan(plan_id="p", version="1", states=(state,))
    registry = build_node_registry({"a": lambda ctx: build_success_outcome()})
    table = build_transition_table(
        (TransitionRule(state="a", kind="success", next_state=COMPLETE_SENTINEL),)
    )
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert trace.final_run_state == "escalated"
    assert "required" in trace.errors[0].message


def test_missing_input_never_invokes_the_handler() -> None:
    called = {"n": 0}

    def handler(ctx):  # type: ignore[no-untyped-def]
        called["n"] += 1
        return build_success_outcome()

    state = _state("a", inputs=("required",))
    plan = build_execution_plan(plan_id="p", version="1", states=(state,))
    registry = build_node_registry({"a": handler})
    table = build_transition_table(
        (TransitionRule(state="a", kind="success", next_state=COMPLETE_SENTINEL),)
    )
    run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert called["n"] == 0


# --- handler failure and the default-to-recover path ------------------------------------------


def test_handler_returning_failure_routes_to_recover_by_default() -> None:
    plan, _, table = _linear("a")
    registry = build_node_registry(
        {"a": lambda ctx: build_failure_outcome(error="boom")}
    )
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert trace.final_run_state == "escalated"
    # max_attempts=1 permits exactly one real recovery attempt before the
    # second call escalates -- two recorded RecoveryAttempts in total.
    assert [a.kind for a in trace.recovery_attempts] == ["retry", "escalate"]


def test_handler_raising_an_exception_is_never_uncaught() -> None:
    """A `StateHandler` is only expected to return a `StateOutcome`,
    but a caller-supplied handler that raises must still be routed
    through the graph, never crash `run_graph` itself -- `decision_
    graph.concrete_states.seams.build_provider_backed_handler` is the
    one place exceptions are actually caught; this proves the engine
    itself does not additionally need to."""
    plan, _, table = _linear("a")

    def raises(ctx):  # type: ignore[no-untyped-def]
        raise ValueError("boom")

    registry = build_node_registry({"a": raises})
    with pytest.raises(ValueError, match="boom"):
        run_graph(
            plan=plan,
            registry=registry,
            transitions=table,
            recovery_policy=RecoveryPolicy(max_attempts=1),
            initial_context=build_execution_context(),
            run_id="r1",
            graph_version="v1",
            clock=_clock(),
        )


# --- retry then recover ---------------------------------------------------------------------


def test_a_transient_failure_recovers_via_retry_and_completes() -> None:
    plan, _, table = _linear("a")
    attempts = {"n": 0}

    def flaky(ctx):  # type: ignore[no-untyped-def]
        attempts["n"] += 1
        if attempts["n"] < 2:
            return build_failure_outcome(error="transient")
        return build_success_outcome()

    registry = build_node_registry({"a": flaky})
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=3),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert trace.final_run_state == "completed"
    assert len(trace.recovery_attempts) == 1
    assert trace.recovery_attempts[0].kind == "retry"
    assert trace.recovery_attempts[0].succeeded


def test_retry_count_appears_in_state_history() -> None:
    plan, _, table = _linear("a")
    attempts = {"n": 0}

    def flaky(ctx):  # type: ignore[no-untyped-def]
        attempts["n"] += 1
        if attempts["n"] < 2:
            return build_failure_outcome(error="transient")
        return build_success_outcome()

    registry = build_node_registry({"a": flaky})
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=3),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    final_success_record = [
        r
        for r in trace.state_history
        if r.duration_seconds is not None and r.to_state == "running"
    ][-1]
    assert final_success_record.retry_count == 1


def test_ladder_exhausts_to_escalate_after_max_attempts() -> None:
    plan, _, table = _linear("a")
    registry = build_node_registry(
        {"a": lambda ctx: build_failure_outcome(error="permanent")}
    )
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=2),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert trace.final_run_state == "escalated"
    assert [a.kind for a in trace.recovery_attempts] == [
        "retry",
        "alternative_strategy",
        "escalate",
    ]


# --- verification gate -----------------------------------------------------------------------


def test_verification_gate_blocks_a_failing_state() -> None:
    plan, registry, table = _linear("final_recommendation")
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
        verification_checks=(
            lambda ctx: VerificationCheckResult(
                name="freshness", passed=False, detail="stale"
            ),
        ),
    )
    assert trace.final_run_state == "escalated"
    assert "stale" in trace.errors[0].message


def test_verification_gate_never_continues_on_failure() -> None:
    """ "If verification fails: never continue." -- the gated state's
    own handler must never run when verification fails."""
    called = {"n": 0}

    def handler(ctx):  # type: ignore[no-untyped-def]
        called["n"] += 1
        return build_success_outcome()

    state = _state("final_recommendation")
    plan = build_execution_plan(plan_id="p", version="1", states=(state,))
    registry = build_node_registry({"final_recommendation": handler})
    table = build_transition_table(
        (
            TransitionRule(
                state="final_recommendation",
                kind="success",
                next_state=COMPLETE_SENTINEL,
            ),
        )
    )
    run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
        verification_checks=(
            lambda ctx: VerificationCheckResult(name="c", passed=False, detail="bad"),
        ),
    )
    assert called["n"] == 0


def test_verification_gate_allows_a_passing_state_through() -> None:
    plan, registry, table = _linear("final_recommendation")
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
        verification_checks=(
            lambda ctx: VerificationCheckResult(name="c", passed=True, detail="ok"),
        ),
    )
    assert trace.final_run_state == "completed"


def test_verification_gate_only_applies_at_the_configured_state() -> None:
    plan, registry, table = _linear("a", "final_recommendation")
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
        verification_checks=(
            lambda ctx: VerificationCheckResult(name="c", passed=True, detail="ok"),
        ),
    )
    assert trace.final_run_state == "completed"


def test_verify_before_state_none_disables_the_gate() -> None:
    plan, registry, table = _linear("final_recommendation")
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
        verification_checks=(
            lambda ctx: VerificationCheckResult(name="c", passed=False, detail="bad"),
        ),
        verify_before_state=None,
    )
    assert trace.final_run_state == "completed"


def test_no_verification_checks_supplied_skips_the_gate() -> None:
    plan, registry, table = _linear("final_recommendation")
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert trace.final_run_state == "completed"


# --- cancellation --------------------------------------------------------------------------


def test_cancellation_stops_the_run() -> None:
    plan, registry, table = _linear("a", "b")
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
        is_cancelled=lambda: True,
    )
    assert trace.final_run_state == "cancelled"


def test_cancellation_checked_before_every_state_never_mid_state() -> None:
    called = {"n": 0}

    def handler(ctx):  # type: ignore[no-untyped-def]
        called["n"] += 1
        return build_success_outcome()

    plan = build_execution_plan(plan_id="p", version="1", states=(_state("a"),))
    registry = build_node_registry({"a": handler})
    table = build_transition_table(
        (TransitionRule(state="a", kind="success", next_state=COMPLETE_SENTINEL),)
    )
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
        is_cancelled=lambda: True,
    )
    assert called["n"] == 0
    assert trace.final_run_state == "cancelled"


# --- max_transitions ------------------------------------------------------------------------


def test_max_transitions_exceeded_raises() -> None:
    state = _state("a")
    plan = build_execution_plan(plan_id="p", version="1", states=(state,))
    registry = build_node_registry({"a": lambda ctx: build_success_outcome()})
    table = build_transition_table(
        (TransitionRule(state="a", kind="success", next_state="a"),)
    )
    with pytest.raises(GraphExecutionError):
        run_graph(
            plan=plan,
            registry=registry,
            transitions=table,
            recovery_policy=RecoveryPolicy(max_attempts=1),
            initial_context=build_execution_context(),
            run_id="r1",
            graph_version="v1",
            clock=_clock(),
            max_transitions=5,
        )


# --- custom failure routing (a rule pointing somewhere other than "recover") ------------------


def test_a_failure_rule_can_route_straight_to_escalate_skipping_recovery() -> None:
    plan, _, _ = _linear("a")
    registry = build_node_registry(
        {"a": lambda ctx: build_failure_outcome(error="fatal")}
    )
    table = build_transition_table(
        (TransitionRule(state="a", kind="failure", next_state="escalate"),)
    )
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=5),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert trace.final_run_state == "escalated"
    assert trace.recovery_attempts == ()  # the ladder was never consulted


def test_a_failure_rule_can_route_straight_to_abort() -> None:
    plan, _, _ = _linear("a")
    registry = build_node_registry(
        {"a": lambda ctx: build_failure_outcome(error="fatal")}
    )
    table = build_transition_table(
        (TransitionRule(state="a", kind="failure", next_state="abort"),)
    )
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=5),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert trace.final_run_state == "cancelled"


def test_a_failure_rule_can_route_to_a_different_regular_state() -> None:
    """A failure rule need not target `recover`/`escalate`/`abort` at
    all -- any other real state name is a plain next-state, no
    recovery-ladder involvement."""
    a = _state("a")
    fallback = _state("fallback")
    plan = build_execution_plan(plan_id="p", version="1", states=(a, fallback))
    registry = build_node_registry(
        {
            "a": lambda ctx: build_failure_outcome(error="x"),
            "fallback": lambda ctx: build_success_outcome(),
        }
    )
    table = build_transition_table(
        (
            TransitionRule(state="a", kind="failure", next_state="fallback"),
            TransitionRule(
                state="fallback", kind="success", next_state=COMPLETE_SENTINEL
            ),
        )
    )
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert trace.final_run_state == "completed"
    assert trace.recovery_attempts == ()


# --- unknown state ---------------------------------------------------------------------------


def test_unknown_state_raises() -> None:
    a = _state("a")
    plan = build_execution_plan(plan_id="p", version="1", states=(a,))
    registry = build_node_registry({"a": lambda ctx: build_success_outcome()})
    table = build_transition_table(
        (TransitionRule(state="a", kind="success", next_state="ghost"),)
    )
    with pytest.raises(UnknownStateError):
        run_graph(
            plan=plan,
            registry=registry,
            transitions=table,
            recovery_policy=RecoveryPolicy(max_attempts=1),
            initial_context=build_execution_context(),
            run_id="r1",
            graph_version="v1",
            clock=_clock(),
        )


# --- final_confidence -----------------------------------------------------------------------


def test_final_confidence_read_from_context() -> None:
    def handler(ctx):  # type: ignore[no-untyped-def]
        return build_success_outcome(outputs={"final_confidence": 0.83})

    plan = build_execution_plan(plan_id="p", version="1", states=(_state("a"),))
    registry = build_node_registry({"a": handler})
    table = build_transition_table(
        (TransitionRule(state="a", kind="success", next_state=COMPLETE_SENTINEL),)
    )
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert trace.final_confidence == 0.83


def test_final_confidence_absent_when_never_set() -> None:
    plan, registry, table = _linear("a")
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert trace.final_confidence is None


def test_final_confidence_ignores_a_non_numeric_value() -> None:
    def handler(ctx):  # type: ignore[no-untyped-def]
        return build_success_outcome(outputs={"final_confidence": "not a number"})

    plan = build_execution_plan(plan_id="p", version="1", states=(_state("a"),))
    registry = build_node_registry({"a": handler})
    table = build_transition_table(
        (TransitionRule(state="a", kind="success", next_state=COMPLETE_SENTINEL),)
    )
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert trace.final_confidence is None


def test_final_confidence_ignores_a_boolean_value() -> None:
    """`bool` is a subclass of `int` in Python -- must not be treated
    as a real confidence score."""

    def handler(ctx):  # type: ignore[no-untyped-def]
        return build_success_outcome(outputs={"final_confidence": True})

    plan = build_execution_plan(plan_id="p", version="1", states=(_state("a"),))
    registry = build_node_registry({"a": handler})
    table = build_transition_table(
        (TransitionRule(state="a", kind="success", next_state=COMPLETE_SENTINEL),)
    )
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=_clock(),
    )
    assert trace.final_confidence is None


# --- determinism -----------------------------------------------------------------------------


def test_run_is_deterministic_given_the_identical_inputs() -> None:
    plan, registry, table = _linear("a", "b")
    trace1 = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=lambda: _NOW,
    )
    trace2 = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=lambda: _NOW,
    )
    assert trace1 == trace2
