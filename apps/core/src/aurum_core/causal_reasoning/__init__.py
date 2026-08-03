"""`aurum_core.causal_reasoning` -- the Causal Reasoning Engine
(`docs/80`, ADR-0064). A deterministic, domain-agnostic causal
inference substrate: dependency reasoning, intervention reasoning,
assumption tracking, consequence propagation, counterfactual
scaffolding, and causal explanation generation, sitting between
Symbolic Reasoning and the Domain Model Engine:

```
Knowledge Graph Engine -> Symbolic Reasoning -> Causal Reasoning
Engine -> Domain Model Engine -> Hypothesis Generation
```

**Infrastructure only.** It contains no finance, economics, medicine,
biology, chemistry, physics, engineering, legal reasoning, machine
learning, statistics, Bayesian inference, probability distributions,
optimization, Monte Carlo, or domain-specific causal models. No
Bayesian Networks, no Pearl do-calculus, no structural equation
modelling, no DAG learning, no causal discovery, no statistical
estimation -- only deterministic causal infrastructure. `Cause.label`/
`Effect.label`/`CausalRelation.mechanism`/`Assumption.description` are
open strings, never a closed ontology.

**Every algorithm is deterministic and terminates.** `CausalModel.
entities`/`relations`/`assumptions` are always canonically sorted
(`entity_sort_key`/`relation_sort_key`/`assumption_sort_key`)
regardless of construction order; every traversal in `propagation.py`
is an iterative, visited-set-guarded BFS -- cycle-safe by construction,
never recursive, never probabilistic. A causal loop (`cause.id ==
effect.id`, or a longer cycle) is a first-class, correctly-reasoned-
about scenario, never an error.

**Counterfactuals report structural consequences only.** `counterfactuals
.counterfactual_evaluation` answers "if X were removed / Y were added /
assumption A changed" by comparing `ImpactAnalysis` before and after a
hypothetical, read-only modification -- which entities become newly
reachable, newly unreachable, or stay reachable. Never a probability,
never a magnitude.

**Every inference is fully explained and reproducible.** `explanation.
generate_explanation` produces a reasoning trace, supporting
assumptions, causal chain, dependency chain, intervention history,
affected entities, and a human-readable narrative, plus the full
recursive `ExplanationTree` it was built from -- the same `CausalModel`
and entity id always produce the same `Explanation`.

**Immutable, copy-on-write throughout.** `CausalModel`/`ReasoningSession`
/`SingleSessionSource`/`CausalModelStore` are never mutated in place;
every modification returns a new value, the same discipline `aurum_core
.knowledge_graph_engine.Graph` (Milestone 61) and `aurum_core.
symbolic_reasoning.KnowledgeBase` (Milestone 60) each established.

**No package may become tightly coupled** (the milestone's own words).
This package depends only on `aurum_core.edge_intelligence.identifiers
.derive_identifier` (a tiny, stateless leaf utility) as a genuine cross-
package dependency; its own core graph algorithms are independently
implemented rather than reusing `knowledge_graph_engine.traversal`.
Integration with `knowledge_graph_engine`/`symbolic_reasoning` lives
entirely in `adapters/`, a one-directional bridge neither upstream
package imports back. This package does not import `aurum_core.
domain_models` at all -- the pipeline places Domain Model Engine
*downstream* of Causal Reasoning, so the dependency runs the other way:
`store.CausalStore`, `session.ReasoningSource`, and `renderer.
ExplanationRenderer` are the stable Protocols a future Domain Model
Engine milestone depends on instead.

See the module-level docstrings for the full design; this file only
re-exports the public interface.
"""

from aurum_core.causal_reasoning.assumptions import (
    Assumption,
    InvalidAssumptionError,
    assumption_sort_key,
    build_assumption,
)
from aurum_core.causal_reasoning.context import (
    InvalidReasoningContextError,
    ReasoningContext,
    build_reasoning_context,
    reasoning_context_sort_key,
    with_active_assumption,
    without_active_assumption,
)
from aurum_core.causal_reasoning.counterfactuals import (
    Counterfactual,
    CounterfactualScenario,
    InvalidCounterfactualError,
    build_counterfactual,
    counterfactual_evaluation,
    counterfactual_sort_key,
)
from aurum_core.causal_reasoning.engine import CausalEngine, build_causal_engine
from aurum_core.causal_reasoning.entities import (
    Cause,
    Effect,
    InvalidEntityError,
    as_cause,
    as_effect,
    entity_sort_key,
)
from aurum_core.causal_reasoning.explanation import (
    Explanation,
    ExplanationNode,
    ExplanationTree,
    generate_explanation,
    generate_explanation_tree,
)
from aurum_core.causal_reasoning.impact import ImpactAnalysis, impact_analysis
from aurum_core.causal_reasoning.influence import (
    Influence,
    forward_influence_tracing,
    influence_sort_key,
)
from aurum_core.causal_reasoning.interventions import (
    KNOWN_MODIFICATION_KINDS,
    Intervention,
    InvalidInterventionError,
    apply_intervention,
    build_intervention,
    intervention_sort_key,
    validate_modification_shape,
)
from aurum_core.causal_reasoning.model import (
    CausalModel,
    InvalidCausalModelError,
    build_causal_model,
)
from aurum_core.causal_reasoning.propagation import (
    PropagationPath,
    PropagationStep,
    UnknownEntityError,
    cause_propagation,
    dependency_expansion,
    propagate_with_predecessors,
    reconstruct_path,
    transitive_causal_closure,
)
from aurum_core.causal_reasoning.relations import (
    CausalRelation,
    Dependency,
    InvalidCausalRelationError,
    build_causal_relation,
    dependency_from_relation,
    dependency_sort_key,
    relation_sort_key,
)
from aurum_core.causal_reasoning.renderer import (
    ExplanationRenderer,
    PlainTextExplanationRenderer,
    build_plain_text_renderer,
)
from aurum_core.causal_reasoning.session import (
    InvalidReasoningSessionError,
    ReasoningSession,
    ReasoningSource,
    SingleSessionSource,
    apply_intervention_to_session,
    build_reasoning_session,
    build_single_session_source,
    explain_in_session,
)
from aurum_core.causal_reasoning.store import (
    CausalModelStore,
    CausalStore,
    build_causal_model_store,
)
from aurum_core.causal_reasoning.trace import (
    CausalTrace,
    backward_cause_tracing,
    causal_trace_reconstruction,
    trace_sort_key,
)
from aurum_core.causal_reasoning.validation import (
    AssumptionValidationResult,
    DependencyConsistencyResult,
    validate_assumptions,
    validate_dependency_consistency,
)

__all__ = [
    "KNOWN_MODIFICATION_KINDS",
    "Assumption",
    "AssumptionValidationResult",
    "CausalEngine",
    "CausalModel",
    "CausalModelStore",
    "CausalRelation",
    "CausalStore",
    "CausalTrace",
    "Cause",
    "Counterfactual",
    "CounterfactualScenario",
    "Dependency",
    "DependencyConsistencyResult",
    "Effect",
    "Explanation",
    "ExplanationNode",
    "ExplanationRenderer",
    "ExplanationTree",
    "ImpactAnalysis",
    "Influence",
    "Intervention",
    "InvalidAssumptionError",
    "InvalidCausalModelError",
    "InvalidCausalRelationError",
    "InvalidCounterfactualError",
    "InvalidEntityError",
    "InvalidInterventionError",
    "InvalidReasoningContextError",
    "InvalidReasoningSessionError",
    "PlainTextExplanationRenderer",
    "PropagationPath",
    "PropagationStep",
    "ReasoningContext",
    "ReasoningSession",
    "ReasoningSource",
    "SingleSessionSource",
    "UnknownEntityError",
    "apply_intervention",
    "apply_intervention_to_session",
    "as_cause",
    "as_effect",
    "assumption_sort_key",
    "backward_cause_tracing",
    "build_assumption",
    "build_causal_engine",
    "build_causal_model",
    "build_causal_model_store",
    "build_causal_relation",
    "build_counterfactual",
    "build_intervention",
    "build_plain_text_renderer",
    "build_reasoning_context",
    "build_reasoning_session",
    "build_single_session_source",
    "causal_trace_reconstruction",
    "cause_propagation",
    "counterfactual_evaluation",
    "counterfactual_sort_key",
    "dependency_expansion",
    "dependency_from_relation",
    "dependency_sort_key",
    "entity_sort_key",
    "explain_in_session",
    "forward_influence_tracing",
    "generate_explanation",
    "generate_explanation_tree",
    "impact_analysis",
    "influence_sort_key",
    "intervention_sort_key",
    "propagate_with_predecessors",
    "reasoning_context_sort_key",
    "reconstruct_path",
    "relation_sort_key",
    "trace_sort_key",
    "transitive_causal_closure",
    "validate_assumptions",
    "validate_dependency_consistency",
    "validate_modification_shape",
    "with_active_assumption",
    "without_active_assumption",
]
