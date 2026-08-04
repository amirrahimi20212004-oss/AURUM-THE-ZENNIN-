"""`StateHandler`/`VerificationCheck` (`docs/81` §5/§13) -- both are
`Protocol`-typed pluggable seams, deliberately never a base class a
real implementation must inherit from ("dependency injection," "no
state may directly call another"). This file proves conformance
against genuinely independent implementations -- plain functions,
lambdas, and unrelated classes that structurally satisfy the callable
shape without ever importing or subclassing anything from
`decision_graph` -- the same discipline `test_causal_reasoning_
protocol_conformance.py` established for this milestone arc.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

import pytest

from aurum_core.decision_graph.context import ExecutionContext, build_execution_context
from aurum_core.decision_graph.engine import run_graph
from aurum_core.decision_graph.outcomes import (
    StateOutcome,
    build_failure_outcome,
    build_success_outcome,
)
from aurum_core.decision_graph.plan import build_execution_plan
from aurum_core.decision_graph.recovery import RecoveryPolicy
from aurum_core.decision_graph.registry import build_node_registry
from aurum_core.decision_graph.states import (
    RetryPolicy,
    StateDefinition,
    StateHandler,
    Timeout,
    build_state_definition,
)
from aurum_core.decision_graph.transitions import TransitionRule, build_transition_table
from aurum_core.decision_graph.verification import (
    VerificationCheck,
    VerificationCheckResult,
    run_verification,
)

_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _state(name: str) -> StateDefinition:
    return build_state_definition(
        name=name,
        description="d",
        success_criteria="ok",
        failure_criteria="not ok",
        retry_policy=RetryPolicy(max_attempts=2),
        timeout=Timeout(seconds=5.0),
    )


# --- StateHandler: a plain function -----------------------------------------------------


def _function_handler(context: ExecutionContext) -> StateOutcome:
    return build_success_outcome(outputs={"seen": context.get_or("x", None)})


def test_a_plain_function_satisfies_state_handler() -> None:
    outcome = _function_handler(build_execution_context({"x": 1}))
    assert outcome.success
    assert outcome.outputs == {"seen": 1}


def test_a_plain_function_handler_drives_a_real_run() -> None:
    state = _state("only")
    plan = build_execution_plan(plan_id="p", version="1", states=(state,))
    registry = build_node_registry({"only": _function_handler})
    table = build_transition_table(
        (TransitionRule(state="only", kind="success", next_state="__complete__"),)
    )
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context({"x": 42}),
        run_id="r",
        graph_version="v",
        clock=lambda: _NOW,
    )
    assert trace.final_run_state == "completed"


# --- StateHandler: a lambda ------------------------------------------------------------


def test_a_lambda_satisfies_state_handler() -> None:
    handler: StateHandler = lambda context: build_success_outcome()  # noqa: E731
    outcome = handler(build_execution_context())
    assert outcome.success


# --- StateHandler: an independent, unrelated class with __call__ -----------------------


@dataclass
class _CountingHandler:
    """Structurally satisfies `StateHandler` without inheriting from
    it or importing anything from `decision_graph.states` -- Protocol
    conformance is structural, never nominal."""

    calls: list[ExecutionContext]

    def __call__(self, context: ExecutionContext) -> StateOutcome:
        self.calls.append(context)
        return build_success_outcome(outputs={"call_count": len(self.calls)})


def test_an_independent_class_instance_satisfies_state_handler() -> None:
    handler = _CountingHandler(calls=[])
    outcome = handler(build_execution_context())
    assert outcome.success
    assert outcome.outputs == {"call_count": 1}
    assert len(handler.calls) == 1


def test_an_independent_class_instance_drives_a_real_run() -> None:
    handler = _CountingHandler(calls=[])
    state = _state("only")
    plan = build_execution_plan(plan_id="p", version="1", states=(state,))
    registry = build_node_registry({"only": handler})
    table = build_transition_table(
        (TransitionRule(state="only", kind="success", next_state="__complete__"),)
    )
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r",
        graph_version="v",
        clock=lambda: _NOW,
    )
    assert trace.final_run_state == "completed"
    assert len(handler.calls) == 1


# --- StateHandler: a class with a bound method, not __call__ ---------------------------


class _MethodHandler:
    def handle(self, context: ExecutionContext) -> StateOutcome:
        return build_failure_outcome(error="always fails")


def test_a_bound_method_satisfies_state_handler() -> None:
    handler: StateHandler = _MethodHandler().handle
    outcome = handler(build_execution_context())
    assert not outcome.success
    assert outcome.error == "always fails"


# --- StateHandler: an implementation that raises is still a valid Python callable ------


def _raising_handler(context: ExecutionContext) -> StateOutcome:
    raise RuntimeError("boom")


def test_a_raising_handler_is_still_structurally_a_state_handler() -> None:
    """`StateHandler` only constrains the call signature -- whether a
    given call raises is a runtime concern for whatever wraps it
    (`concrete_states.seams.build_provider_backed_handler` is the one
    place in this package that catches and converts to a
    `StateOutcome`; the bare `Protocol` itself makes no such promise)."""
    with pytest.raises(RuntimeError, match="boom"):
        _raising_handler(build_execution_context())


# --- VerificationCheck: a plain function ------------------------------------------------


def _freshness_check(context: ExecutionContext) -> VerificationCheckResult:
    return VerificationCheckResult(name="freshness", passed=True, detail="fresh")


def test_a_plain_function_satisfies_verification_check() -> None:
    report = run_verification(build_execution_context(), (_freshness_check,))
    assert report.passed


# --- VerificationCheck: a lambda --------------------------------------------------------


def test_a_lambda_satisfies_verification_check() -> None:
    check: VerificationCheck = lambda context: VerificationCheckResult(  # noqa: E731
        name="agreement", passed=False, detail="providers disagree"
    )
    report = run_verification(build_execution_context(), (check,))
    assert not report.passed
    assert report.failures()[0].name == "agreement"


# --- VerificationCheck: an independent class with __call__ ------------------------------


@dataclass
class _ThresholdCheck:
    """Structurally satisfies `VerificationCheck` without inheriting
    from it -- the same structural, non-nominal conformance proof as
    `_CountingHandler` above."""

    minimum: float

    def __call__(self, context: ExecutionContext) -> VerificationCheckResult:
        value = context.get_or("confidence", 0.0)
        passed = (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and value >= self.minimum
        )
        return VerificationCheckResult(
            name="confidence_threshold", passed=passed, detail=f"minimum={self.minimum}"
        )


def test_an_independent_class_instance_satisfies_verification_check() -> None:
    check = _ThresholdCheck(minimum=0.5)
    passing = check(build_execution_context({"confidence": 0.9}))
    failing = check(build_execution_context({"confidence": 0.1}))
    assert passing.passed
    assert not failing.passed


def test_mixed_independent_verification_checks_combine_via_run_verification() -> None:
    checks: tuple[VerificationCheck, ...] = (
        _freshness_check,
        _ThresholdCheck(minimum=0.5),
    )
    report = run_verification(build_execution_context({"confidence": 0.9}), checks)
    assert report.passed
    assert len(report.results) == 2


def test_mixed_independent_verification_checks_never_short_circuit() -> None:
    checks: tuple[VerificationCheck, ...] = (
        lambda ctx: VerificationCheckResult(name="a", passed=False, detail="fail a"),
        lambda ctx: VerificationCheckResult(name="b", passed=False, detail="fail b"),
    )
    report = run_verification(build_execution_context(), checks)
    assert len(report.failures()) == 2


# --- an independent VerificationCheck plugged through a real run_graph verification gate ---


def test_an_independent_verification_check_gates_a_real_run() -> None:
    state = _state("final_recommendation")
    plan = build_execution_plan(plan_id="p", version="1", states=(state,))
    registry = build_node_registry(
        {"final_recommendation": lambda ctx: build_success_outcome()}
    )
    table = build_transition_table(
        (
            TransitionRule(
                state="final_recommendation", kind="success", next_state="__complete__"
            ),
        )
    )
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r",
        graph_version="v",
        clock=lambda: _NOW,
        verification_checks=(_ThresholdCheck(minimum=0.9),),
    )
    assert trace.final_run_state == "escalated"
