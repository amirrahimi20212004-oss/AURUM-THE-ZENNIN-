"""`aurum_core.decision_graph` -- the Decision Graph Engine (`docs/81`,
ADR-0065, Milestone 63A). A deterministic, domain-agnostic graph-based
execution engine: explicit states, rule-based transitions, an
immutable/hashed/versioned execution plan, deterministic recovery, and
a fully reproducible, JSON-exportable execution trace, replacing
implicit "whatever happens next" control flow with a graph every
transition is controlled by.

```
decision_graph (this package)
        |
        v
research_orchestrator (optional execution backend, Milestone 36/63A)
        |
        v
(future) UltronCoordinator / forecasting / Monte Carlo / portfolio
optimization / explainability / every future intelligence module
```

**Infrastructure only.** It contains no finance, forecasting, Monte
Carlo, portfolio, or risk *computation* of its own -- every one of the
milestone's own named states (`states/concrete.py`) is a real,
working seam a caller's own domain logic plugs a `StateHandler` into,
never a fabricated result. "No state may directly call another. All
transitions must be controlled by the graph."

**Never LLM-driven.** `TransitionTable` is a plain, explicit,
caller-supplied rule table (`docs/81` §7); `RecoveryPolicy`'s own
ladder (`docs/81` §9) is a pure function of "how many attempts so far"
-- nothing in this package infers, guesses, or asks a model what
happens next.

**Immutable, copy-on-write throughout.** `ExecutionPlan` (frozen,
content-hashed, versioned, no mutator at all -- see `plan.py`'s own
docstring for why), `ExecutionContext`, `NodeRegistry`, `StateMachine`,
`TransitionTable`, `DependencyGraph` are never mutated in place; every
modification returns a new value, the same discipline every milestone
since M55 has established.

See the module-level docstrings for the full design; this file only
re-exports the public interface.
"""

from aurum_core.decision_graph.context import (
    ExecutionContext,
    JsonValue,
    UnknownContextKeyError,
    build_execution_context,
)
from aurum_core.decision_graph.dependency_graph import (
    DependencyEdge,
    DependencyGraph,
    InvalidDependencyGraphError,
    build_dependency_graph,
    dependency_edge_sort_key,
)
from aurum_core.decision_graph.engine import (
    COMPLETE_SENTINEL,
    GraphExecutionError,
    UnknownStateError,
    run_graph,
)
from aurum_core.decision_graph.explainability import (
    ExplanationCategory,
    ExplanationEntry,
    GraphExplanation,
    explain_execution,
    explanation_entry_sort_key,
)
from aurum_core.decision_graph.identifiers import derive_plan_hash
from aurum_core.decision_graph.observability import (
    GraphMetrics,
    NodeRuntimeStats,
    compute_metrics,
    node_runtime_stats_sort_key,
)
from aurum_core.decision_graph.outcomes import (
    InvalidStateOutcomeError,
    StateOutcome,
    build_failure_outcome,
    build_success_outcome,
)
from aurum_core.decision_graph.plan import (
    ExecutionPlan,
    InvalidExecutionPlanError,
    build_execution_plan,
)
from aurum_core.decision_graph.provenance import (
    DecisionProvenance,
    build_decision_provenance,
)
from aurum_core.decision_graph.recovery import (
    InvalidRecoveryPolicyError,
    RecoveryPolicy,
    RecoveryStep,
    RecoveryStepKind,
    next_recovery_step,
)
from aurum_core.decision_graph.registry import (
    DuplicateHandlerError,
    NodeRegistry,
    UnknownHandlerError,
    build_node_registry,
)
from aurum_core.decision_graph.replay import (
    ReplayEvent,
    ReplayEventKind,
    ReplayResult,
    replay_event_sort_key,
    replay_trace,
)
from aurum_core.decision_graph.reports import (
    GraphExecutionReport,
    build_execution_report,
)
from aurum_core.decision_graph.state_machine import (
    ALL_RUN_STATES,
    IllegalRunTransitionError,
    RunState,
    StateMachine,
    TransitionRecord,
    assert_legal_run_transition,
    is_terminal,
    transition_record_sort_key,
)
from aurum_core.decision_graph.states import (
    InvalidStateDefinitionError,
    RetryPolicy,
    StateDefinition,
    StateHandler,
    Timeout,
    build_state_definition,
    state_definition_sort_key,
)
from aurum_core.decision_graph.trace import (
    DecisionTraceEntry,
    ExecutionError,
    ExecutionTrace,
    RecoveryAttempt,
    StateExecutionRecord,
    VerificationSnapshot,
)
from aurum_core.decision_graph.transitions import (
    AmbiguousTransitionError,
    TransitionKind,
    TransitionRule,
    TransitionTable,
    UnknownTransitionError,
    build_transition_table,
    transition_rule_sort_key,
)
from aurum_core.decision_graph.verification import (
    VerificationCheck,
    VerificationCheckResult,
    VerificationReport,
    run_verification,
    verification_check_result_sort_key,
)
from aurum_core.decision_graph.visualization import (
    render_escalation_path,
    render_execution_path,
    render_recovery_path,
    render_static_graph,
)

__all__ = [
    "ALL_RUN_STATES",
    "COMPLETE_SENTINEL",
    "AmbiguousTransitionError",
    "DecisionProvenance",
    "DecisionTraceEntry",
    "DependencyEdge",
    "DependencyGraph",
    "DuplicateHandlerError",
    "ExecutionContext",
    "ExecutionError",
    "ExecutionPlan",
    "ExecutionTrace",
    "ExplanationCategory",
    "ExplanationEntry",
    "GraphExecutionError",
    "GraphExecutionReport",
    "GraphExplanation",
    "GraphMetrics",
    "IllegalRunTransitionError",
    "InvalidDependencyGraphError",
    "InvalidExecutionPlanError",
    "InvalidRecoveryPolicyError",
    "InvalidStateDefinitionError",
    "InvalidStateOutcomeError",
    "JsonValue",
    "NodeRegistry",
    "NodeRuntimeStats",
    "RecoveryAttempt",
    "RecoveryPolicy",
    "RecoveryStep",
    "RecoveryStepKind",
    "ReplayEvent",
    "ReplayEventKind",
    "ReplayResult",
    "RetryPolicy",
    "RunState",
    "StateDefinition",
    "StateExecutionRecord",
    "StateHandler",
    "StateMachine",
    "StateOutcome",
    "Timeout",
    "TransitionKind",
    "TransitionRecord",
    "TransitionRule",
    "TransitionTable",
    "UnknownContextKeyError",
    "UnknownHandlerError",
    "UnknownStateError",
    "UnknownTransitionError",
    "VerificationCheck",
    "VerificationCheckResult",
    "VerificationReport",
    "VerificationSnapshot",
    "assert_legal_run_transition",
    "build_decision_provenance",
    "build_dependency_graph",
    "build_execution_context",
    "build_execution_plan",
    "build_execution_report",
    "build_failure_outcome",
    "build_node_registry",
    "build_state_definition",
    "build_success_outcome",
    "build_transition_table",
    "compute_metrics",
    "dependency_edge_sort_key",
    "derive_plan_hash",
    "explain_execution",
    "explanation_entry_sort_key",
    "is_terminal",
    "next_recovery_step",
    "node_runtime_stats_sort_key",
    "render_escalation_path",
    "render_execution_path",
    "render_recovery_path",
    "render_static_graph",
    "replay_event_sort_key",
    "replay_trace",
    "run_graph",
    "run_verification",
    "state_definition_sort_key",
    "transition_record_sort_key",
    "transition_rule_sort_key",
    "verification_check_result_sort_key",
]
