"""The sixteen concrete states (`docs/81` §3) -- the milestone's own
thirteen required graph states plus its three named failure states,
each a real `StateDefinition` (name/description/success+failure
criteria/retry policy/timeout/declared inputs+outputs).

**`recover`/`escalate`/`abort` need no registered handler.**
`engine._apply_recovery` drives the deterministic recovery ladder
directly -- letting a *pluggable* handler override it would undermine
the "no infinite loops" structural guarantee the framework itself
promises (see `engine.py`'s own docstring). Their `StateDefinition`s
exist purely so a frozen plan's own metadata and hash cover the whole
graph design, including its failure states, not only the happy path.

**Nine states are genuinely domain-specific and always require an
injected provider** (`build_registry`'s own required keyword
arguments) -- data collection, feature engineering, model selection,
forecasting, risk analysis, Monte Carlo simulation, portfolio impact,
decision scoring, and the final recommendation itself are all real
analytical questions this platform has not yet answered (`docs/81`'s
own "do not proceed to forecasting improvements yet"); this package
never fabricates one. **Four are genuinely generic at this foundation
layer** (planning, data validation, verification, completion) and ship
a real, honest, non-fabricated default -- structural passthrough and
validation only, never a guessed analytical result.
"""

from collections.abc import Mapping

from aurum_core.decision_graph.concrete_states.seams import (
    StateProvider,
    build_provider_backed_handler,
)
from aurum_core.decision_graph.context import ExecutionContext, JsonValue
from aurum_core.decision_graph.registry import NodeRegistry, build_node_registry
from aurum_core.decision_graph.states import (
    RetryPolicy,
    StateDefinition,
    Timeout,
    build_state_definition,
)
from aurum_core.decision_graph.verification import VerificationCheck, run_verification

_STANDARD_RETRY = RetryPolicy(max_attempts=3)
_STANDARD_TIMEOUT = Timeout(seconds=60.0)


def _s(
    name: str,
    description: str,
    success_criteria: str,
    failure_criteria: str,
    *,
    inputs: tuple[str, ...] = (),
    outputs: tuple[str, ...] = (),
    retry_policy: RetryPolicy = _STANDARD_RETRY,
    timeout: Timeout = _STANDARD_TIMEOUT,
) -> StateDefinition:
    return build_state_definition(
        name=name,
        description=description,
        success_criteria=success_criteria,
        failure_criteria=failure_criteria,
        retry_policy=retry_policy,
        timeout=timeout,
        inputs=inputs,
        outputs=outputs,
    )


PLANNING = _s(
    "planning",
    "Assembles the analysis plan for this run from the caller-supplied "
    "objective -- what is being asked, before any data is touched.",
    "An `objective` was supplied and a non-empty plan was assembled from it.",
    "No `objective` was supplied in the execution context.",
    inputs=("objective",),
    outputs=("plan",),
)

DATA_COLLECTION = _s(
    "data_collection",
    "Gathers the raw data this run's plan calls for -- market data, news, "
    "macro data, options data, portfolio data, or any other real source a "
    "caller-injected provider supplies.",
    "The injected data provider returned at least one named data source.",
    "The injected data provider raised, timed out, or returned nothing.",
    inputs=("plan",),
    outputs=("raw_data",),
)

DATA_VALIDATION = _s(
    "data_validation",
    "Validates the collected data is present, non-empty, and structurally "
    "usable before any further processing depends on it.",
    "`raw_data` is present and non-empty.",
    "`raw_data` is missing, empty, or not a supported shape.",
    inputs=("raw_data",),
    outputs=("validated_data",),
)

FEATURE_ENGINEERING = _s(
    "feature_engineering",
    "Derives the named features this run's model selection and forecasting "
    "will consume, from the validated data.",
    "The injected feature provider returned at least one named feature.",
    "The injected feature provider raised or returned nothing.",
    inputs=("validated_data",),
    outputs=("features",),
)

MODEL_SELECTION = _s(
    "model_selection",
    "Selects which model (or method) this run will use to generate its "
    "forecast, from the engineered features.",
    "The injected selector returned a concrete, named model selection.",
    "The injected selector raised or returned no selection.",
    inputs=("features",),
    outputs=("selected_model",),
)

FORECAST_GENERATION = _s(
    "forecast_generation",
    "Generates the forecast the rest of this run's analysis is built on, "
    "using the selected model over the engineered features.",
    "The injected forecaster returned a concrete forecast.",
    "The injected forecaster raised or returned no forecast.",
    inputs=("selected_model", "features"),
    outputs=("forecast",),
)

RISK_ANALYSIS = _s(
    "risk_analysis",
    "Analyzes the risk implications of the generated forecast.",
    "The injected risk analyzer returned a concrete risk assessment.",
    "The injected risk analyzer raised or returned no assessment.",
    inputs=("forecast",),
    outputs=("risk_assessment",),
)

MONTE_CARLO_SIMULATION = _s(
    "monte_carlo_simulation",
    "Runs the injected Monte Carlo (or equivalent scenario) simulation over "
    "the forecast and its risk assessment.",
    "The injected simulation runner returned concrete simulation results.",
    "The injected simulation runner raised or returned no results.",
    inputs=("forecast", "risk_assessment"),
    outputs=("simulation_results",),
)

PORTFOLIO_IMPACT = _s(
    "portfolio_impact",
    "Computes this run's impact on the portfolio, from the simulation " "results.",
    "The injected calculator returned a concrete portfolio impact.",
    "The injected calculator raised or returned no impact.",
    inputs=("simulation_results",),
    outputs=("portfolio_impact",),
)

DECISION_SCORING = _s(
    "decision_scoring",
    "Scores this run's overall decision from its portfolio impact and risk "
    "assessment.",
    "The injected scorer returned a concrete decision score.",
    "The injected scorer raised or returned no score.",
    inputs=("portfolio_impact", "risk_assessment"),
    outputs=("decision_score",),
)

VERIFICATION = _s(
    "verification",
    "Verifies data freshness, provider agreement, confidence thresholds, "
    "missing data, contradictions, and risk limits before any final "
    "recommendation is produced.",
    "Every configured verification check passed.",
    "At least one configured verification check failed.",
    inputs=("decision_score",),
    outputs=("verification_report",),
)

FINAL_RECOMMENDATION = _s(
    "final_recommendation",
    "Produces this run's final recommendation from its decision score and "
    "verification report.",
    "The injected recommender returned a concrete recommendation.",
    "The injected recommender raised or returned no recommendation.",
    inputs=("decision_score", "verification_report"),
    outputs=("recommendation", "final_confidence"),
)

COMPLETE = _s(
    "complete",
    "Marks this run complete and assembles its final summary from the "
    "recommendation.",
    "`recommendation` is present.",
    "`recommendation` is missing.",
    inputs=("recommendation",),
    outputs=("summary",),
)

RECOVER = _s(
    "recover",
    "The deterministic recovery ladder: retry, then an alternative "
    "strategy, then a further retry, then a fallback provider, before "
    "escalating -- driven directly by the engine, per `recovery.py`.",
    "A further attempt was available under the run's own recovery policy.",
    "The recovery ladder was exhausted (`RecoveryPolicy.max_attempts` reached).",
    retry_policy=RetryPolicy(max_attempts=1),
    timeout=Timeout(seconds=5.0),
)

ESCALATE = _s(
    "escalate",
    "The run's recovery ladder is exhausted, or verification failed with no "
    "further recovery available -- the run ends here, for a human (or a "
    "calling system) to resolve.",
    "Never applicable -- `escalate` is itself the terminal outcome of a " "failed run.",
    "Never applicable -- `escalate` is itself the terminal outcome of a " "failed run.",
    retry_policy=RetryPolicy(max_attempts=1),
    timeout=Timeout(seconds=5.0),
)

ABORT = _s(
    "abort",
    "An external caller requested cancellation mid-run, checked once per "
    "transition via the engine's own `is_cancelled` hook.",
    "Never applicable -- `abort` is itself the terminal outcome of a " "cancelled run.",
    "Never applicable -- `abort` is itself the terminal outcome of a " "cancelled run.",
    retry_policy=RetryPolicy(max_attempts=1),
    timeout=Timeout(seconds=5.0),
)

STATE_DEFINITIONS: tuple[StateDefinition, ...] = (
    PLANNING,
    DATA_COLLECTION,
    DATA_VALIDATION,
    FEATURE_ENGINEERING,
    MODEL_SELECTION,
    FORECAST_GENERATION,
    RISK_ANALYSIS,
    MONTE_CARLO_SIMULATION,
    PORTFOLIO_IMPACT,
    DECISION_SCORING,
    VERIFICATION,
    FINAL_RECOMMENDATION,
    COMPLETE,
    RECOVER,
    ESCALATE,
    ABORT,
)
"""`docs/81` §3. Every state the milestone names, in the order it
names them (failure states last)."""

ALL_STATE_NAMES: tuple[str, ...] = tuple(s.name for s in STATE_DEFINITIONS)


# --- real, generic, non-fabricated default providers ---------------------------------------


def _default_planning_provider(context: ExecutionContext) -> Mapping[str, JsonValue]:
    # `get_or` (never `get`) so a genuinely missing key and a present-but-
    # blank one both raise the identical ValueError below, rather than two
    # different exception types for what is, to a caller, the same failure:
    # "no usable objective was supplied."
    objective = context.get_or("objective", None)
    if not objective or (isinstance(objective, str) and not objective.strip()):
        raise ValueError("objective must be a non-empty value")
    return {"plan": {"objective": objective}}


def _default_data_validation_provider(
    context: ExecutionContext,
) -> Mapping[str, JsonValue]:
    raw_data = context.get_or("raw_data", None)
    if raw_data is None:
        raise ValueError("raw_data must not be None")
    if isinstance(raw_data, (list, dict)) and len(raw_data) == 0:
        raise ValueError("raw_data must not be empty")
    return {"validated_data": raw_data}


def build_default_verification_provider(
    checks: tuple[VerificationCheck, ...] = (),
) -> StateProvider:
    """`docs/81` §13. A real default: runs `checks` (empty by default --
    "no checks configured" is a disclosed, honest state, never a
    fabricated pass) and reports the resulting `VerificationReport`.
    Raises on failure so the engine's own missing-input/exception
    path (not the dedicated `verify_before_state` gate -- that is a
    *separate*, engine-level hook this state's own handler does not
    need to duplicate) still routes correctly through Recover."""

    def provider(context: ExecutionContext) -> Mapping[str, JsonValue]:
        report = run_verification(context, checks)
        if not report.passed:
            failed_names = ", ".join(r.name for r in report.failures())
            raise ValueError(f"verification failed: {failed_names}")
        return {
            "verification_report": {
                "passed": report.passed,
                "checks": [
                    {"name": r.name, "passed": r.passed, "detail": r.detail}
                    for r in report.results
                ],
            }
        }

    return provider


def _default_complete_provider(context: ExecutionContext) -> Mapping[str, JsonValue]:
    return {"summary": {"recommendation": context.get("recommendation")}}


def build_registry(
    *,
    data_collector: StateProvider,
    feature_engineer: StateProvider,
    model_selector: StateProvider,
    forecaster: StateProvider,
    risk_analyzer: StateProvider,
    monte_carlo_runner: StateProvider,
    portfolio_impact_calculator: StateProvider,
    decision_scorer: StateProvider,
    final_recommender: StateProvider,
    planner: StateProvider | None = None,
    data_validator: StateProvider | None = None,
    verifier: StateProvider | None = None,
    completer: StateProvider | None = None,
) -> NodeRegistry:
    """`docs/81` §11. Builds the full `NodeRegistry` for the thirteen
    required states -- the nine genuinely domain-specific providers are
    required keyword arguments (never defaulted); the four generic ones
    fall back to a real, honest, non-fabricated default when omitted.
    `recover`/`escalate`/`abort` are deliberately never registered
    here -- see the module docstring."""
    return build_node_registry(
        {
            "planning": build_provider_backed_handler(
                planner or _default_planning_provider
            ),
            "data_collection": build_provider_backed_handler(data_collector),
            "data_validation": build_provider_backed_handler(
                data_validator or _default_data_validation_provider
            ),
            "feature_engineering": build_provider_backed_handler(feature_engineer),
            "model_selection": build_provider_backed_handler(model_selector),
            "forecast_generation": build_provider_backed_handler(forecaster),
            "risk_analysis": build_provider_backed_handler(risk_analyzer),
            "monte_carlo_simulation": build_provider_backed_handler(monte_carlo_runner),
            "portfolio_impact": build_provider_backed_handler(
                portfolio_impact_calculator
            ),
            "decision_scoring": build_provider_backed_handler(decision_scorer),
            "verification": build_provider_backed_handler(
                verifier or build_default_verification_provider()
            ),
            "final_recommendation": build_provider_backed_handler(final_recommender),
            "complete": build_provider_backed_handler(
                completer or _default_complete_provider
            ),
        }
    )
