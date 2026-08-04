"""`concrete_states` (`docs/81` §3, ADR-0065) -- the sixteen concrete
states, their real default providers, and `build_registry`/
`build_default_plan`/`build_default_transition_table`.
"""

import pytest

from aurum_core.decision_graph.concrete_states.concrete import (
    ALL_STATE_NAMES,
    STATE_DEFINITIONS,
    _default_complete_provider,
    _default_data_validation_provider,
    _default_planning_provider,
    build_default_verification_provider,
    build_registry,
)
from aurum_core.decision_graph.concrete_states.default_plan import (
    _HAPPY_PATH,
    build_default_plan,
    build_default_transition_table,
)
from aurum_core.decision_graph.context import build_execution_context
from aurum_core.decision_graph.engine import COMPLETE_SENTINEL, run_graph
from aurum_core.decision_graph.recovery import RecoveryPolicy
from aurum_core.decision_graph.verification import VerificationCheckResult

_REQUIRED_HAPPY_PATH_NAMES = (
    "planning",
    "data_collection",
    "data_validation",
    "feature_engineering",
    "model_selection",
    "forecast_generation",
    "risk_analysis",
    "monte_carlo_simulation",
    "portfolio_impact",
    "decision_scoring",
    "verification",
    "final_recommendation",
    "complete",
)


def _all_providers() -> dict[str, object]:
    return {
        "data_collector": lambda ctx: {"raw_data": {"prices": [1]}},
        "feature_engineer": lambda ctx: {"features": {"x": 1}},
        "model_selector": lambda ctx: {"selected_model": "m"},
        "forecaster": lambda ctx: {"forecast": {"y": 1}},
        "risk_analyzer": lambda ctx: {"risk_assessment": {"var": 1}},
        "monte_carlo_runner": lambda ctx: {"simulation_results": {"paths": 1}},
        "portfolio_impact_calculator": lambda ctx: {"portfolio_impact": {"delta": 1}},
        "decision_scorer": lambda ctx: {"decision_score": {"score": 1}},
        "final_recommender": lambda ctx: {
            "recommendation": "hold",
            "final_confidence": 0.5,
        },
    }


# --- STATE_DEFINITIONS ------------------------------------------------------------------------


def test_state_definitions_has_sixteen_states() -> None:
    assert len(STATE_DEFINITIONS) == 16


def test_all_state_names_matches_state_definitions() -> None:
    assert tuple(s.name for s in STATE_DEFINITIONS) == ALL_STATE_NAMES


@pytest.mark.parametrize("name", _REQUIRED_HAPPY_PATH_NAMES)
def test_every_required_state_is_present(name: str) -> None:
    assert name in ALL_STATE_NAMES


@pytest.mark.parametrize("name", ["recover", "escalate", "abort"])
def test_every_failure_state_is_present(name: str) -> None:
    assert name in ALL_STATE_NAMES


def test_no_duplicate_state_names() -> None:
    assert len(set(ALL_STATE_NAMES)) == len(ALL_STATE_NAMES)


@pytest.mark.parametrize("state", STATE_DEFINITIONS, ids=lambda s: s.name)
def test_every_state_exposes_the_full_metadata_contract(state) -> None:  # type: ignore[no-untyped-def]
    """`docs/81` §5's own required field list, verbatim, checked
    against every one of the sixteen real states, not just a handful."""
    assert state.name
    assert state.description
    assert state.success_criteria
    assert state.failure_criteria
    assert state.retry_policy.max_attempts >= 1
    assert state.timeout.seconds > 0


# --- default providers: real, not fabricated --------------------------------------------------


def test_default_planning_provider_requires_an_objective() -> None:
    with pytest.raises(ValueError, match="objective"):
        _default_planning_provider(build_execution_context({}))


def test_default_planning_provider_passes_through_the_objective() -> None:
    result = _default_planning_provider(
        build_execution_context({"objective": "assess XAU/USD"})
    )
    assert result["plan"] == {"objective": "assess XAU/USD"}


def test_default_planning_provider_rejects_blank_objective() -> None:
    with pytest.raises(ValueError, match="objective"):
        _default_planning_provider(build_execution_context({"objective": "   "}))


def test_default_data_validation_provider_requires_raw_data() -> None:
    with pytest.raises(ValueError, match="raw_data"):
        _default_data_validation_provider(build_execution_context({"raw_data": None}))


def test_default_data_validation_provider_rejects_empty_dict() -> None:
    with pytest.raises(ValueError, match="empty"):
        _default_data_validation_provider(build_execution_context({"raw_data": {}}))


def test_default_data_validation_provider_rejects_empty_list() -> None:
    with pytest.raises(ValueError, match="empty"):
        _default_data_validation_provider(build_execution_context({"raw_data": []}))


def test_default_data_validation_provider_passes_through_valid_data() -> None:
    result = _default_data_validation_provider(
        build_execution_context({"raw_data": {"a": 1}})
    )
    assert result["validated_data"] == {"a": 1}


def test_default_verification_provider_with_no_checks_passes_trivially() -> None:
    provider = build_default_verification_provider(())
    result = provider(build_execution_context())
    report = result["verification_report"]
    assert isinstance(report, dict)
    assert report["passed"] is True


def test_default_verification_provider_raises_on_a_failing_check() -> None:
    checks = (
        lambda ctx: VerificationCheckResult(
            name="freshness", passed=False, detail="stale"
        ),
    )
    provider = build_default_verification_provider(checks)
    with pytest.raises(ValueError, match="freshness"):
        provider(build_execution_context())


def test_default_complete_provider_passes_through_recommendation() -> None:
    result = _default_complete_provider(
        build_execution_context({"recommendation": "hold"})
    )
    assert result["summary"] == {"recommendation": "hold"}


# --- build_registry ------------------------------------------------------------------------


def test_build_registry_registers_every_domain_specific_provider() -> None:
    registry = build_registry(**_all_providers())  # type: ignore[arg-type]
    for name in (
        "data_collection",
        "feature_engineering",
        "model_selection",
        "forecast_generation",
        "risk_analysis",
        "monte_carlo_simulation",
        "portfolio_impact",
        "decision_scoring",
        "final_recommendation",
    ):
        assert registry.has(name)


def test_build_registry_registers_defaults_for_generic_states() -> None:
    registry = build_registry(**_all_providers())  # type: ignore[arg-type]
    for name in ("planning", "data_validation", "verification", "complete"):
        assert registry.has(name)


def test_build_registry_never_registers_recover_escalate_abort() -> None:
    registry = build_registry(**_all_providers())  # type: ignore[arg-type]
    assert not registry.has("recover")
    assert not registry.has("escalate")
    assert not registry.has("abort")


def test_build_registry_accepts_a_custom_planner_override() -> None:
    custom_planner = lambda ctx: {"plan": {"custom": True}}  # noqa: E731
    registry = build_registry(planner=custom_planner, **_all_providers())  # type: ignore[arg-type]
    outcome = registry.get("planning")(build_execution_context())
    assert outcome.outputs == {"plan": {"custom": True}}


# --- build_default_plan / build_default_transition_table -------------------------------------


def test_build_default_plan_has_sixteen_states() -> None:
    assert len(build_default_plan().states) == 16


def test_build_default_plan_is_frozen_and_hashed() -> None:
    plan = build_default_plan()
    assert plan.plan_hash.startswith("plan-")


def test_build_default_plan_states_are_in_declared_order() -> None:
    plan = build_default_plan()
    assert [s.name for s in plan.states] == list(ALL_STATE_NAMES)


def test_happy_path_matches_the_milestones_own_required_order() -> None:
    assert _HAPPY_PATH == _REQUIRED_HAPPY_PATH_NAMES


def test_build_default_transition_table_has_a_success_rule_for_every_happy_path_state() -> (
    None
):
    table = build_default_transition_table()
    for name in _HAPPY_PATH:
        assert table.has_rule(state=name, kind="success")


def test_build_default_transition_table_complete_reaches_the_sentinel() -> None:
    table = build_default_transition_table()
    assert table.next_state(state="complete", kind="success") == COMPLETE_SENTINEL


def test_build_default_transition_table_every_happy_path_state_has_a_failure_rule_to_recover() -> (
    None
):
    table = build_default_transition_table()
    for name in _HAPPY_PATH:
        assert table.next_state(state=name, kind="failure") == "recover"


def test_build_default_transition_table_success_chain_matches_happy_path_order() -> (
    None
):
    table = build_default_transition_table()
    for index in range(len(_HAPPY_PATH) - 1):
        assert (
            table.next_state(state=_HAPPY_PATH[index], kind="success")
            == _HAPPY_PATH[index + 1]
        )


# --- full end-to-end via the default plan -----------------------------------------------------


def test_default_plan_runs_end_to_end_and_completes() -> None:
    plan = build_default_plan()
    registry = build_registry(**_all_providers())  # type: ignore[arg-type]
    table = build_default_transition_table()
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=3),
        initial_context=build_execution_context({"objective": "assess XAU/USD"}),
        run_id="r1",
        graph_version="v1",
    )
    assert trace.final_run_state == "completed"
    assert trace.final_confidence == 0.5


def test_default_plan_with_a_failing_verification_check_escalates() -> None:
    plan = build_default_plan()
    providers = _all_providers()
    providers["verifier"] = build_default_verification_provider(
        (
            lambda ctx: VerificationCheckResult(
                name="freshness", passed=False, detail="stale"
            ),
        )
    )
    registry = build_registry(**providers)  # type: ignore[arg-type]
    table = build_default_transition_table()
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context({"objective": "assess XAU/USD"}),
        run_id="r1",
        graph_version="v1",
    )
    assert trace.final_run_state == "escalated"
