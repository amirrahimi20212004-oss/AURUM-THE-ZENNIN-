"""`operator.operator_intelligence.state` tests -- pure, no database."""

import itertools
from dataclasses import replace

import pytest

from aurum_core.operator.operator_intelligence.facts import OperatorFacts
from aurum_core.operator.operator_intelligence.plan import build_daily_operator_plan
from aurum_core.operator.operator_intelligence.readiness import (
    compute_operator_readiness,
)
from aurum_core.operator.operator_intelligence.state import (
    OperatorState,
    build_operator_state,
)
from aurum_core.operator.operator_intelligence.summary import build_operator_digest
from support.operator_intelligence_fixtures import (
    NOW,
    make_empty_facts,
    make_full_facts,
)


def _state(facts: OperatorFacts) -> OperatorState:
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    return build_operator_state(facts, plan=plan, digest=digest)


def test_state_readiness_level_matches_plan() -> None:
    facts = make_full_facts()
    state = _state(facts)
    assert state.readiness_level == "ready"


def test_state_has_published_decision_true_when_published() -> None:
    facts = make_full_facts(decision_status="published")
    state = _state(facts)
    assert state.has_published_decision is True


def test_state_has_published_decision_false_when_not_published() -> None:
    facts = make_full_facts(decision_status="approved")
    state = _state(facts)
    assert state.has_published_decision is False


def test_state_alert_counts_match_digest() -> None:
    facts = make_full_facts(risk_outcome="rejected")
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    state = build_operator_state(facts, plan=plan, digest=digest)
    assert state.active_critical_alert_count == digest.summary.critical_alert_count
    assert state.active_warning_alert_count == digest.summary.warning_alert_count


def test_state_current_allocation_set_id_populated() -> None:
    facts = make_full_facts()
    assert facts.allocation_set is not None
    state = _state(facts)
    assert state.current_allocation_set_id == facts.allocation_set.allocation_set_id
    assert state.current_allocation_set_version == facts.allocation_set.version


def test_state_current_allocation_set_none_when_no_allocation_set() -> None:
    state = _state(make_empty_facts())
    assert state.current_allocation_set_id is None
    assert state.current_allocation_set_version is None


def test_state_as_of_matches_facts() -> None:
    facts = make_full_facts()
    state = _state(facts)
    assert state.as_of == NOW


def test_state_not_ready_for_empty_facts() -> None:
    state = _state(make_empty_facts())
    assert state.readiness_level == "not_ready"
    assert state.has_published_decision is False


# --- extended boundary / combinatorial coverage -------------------------------------------------


@pytest.mark.parametrize(
    "decision_status,expected_published",
    [
        ("draft", False),
        ("evaluated", False),
        ("approved", False),
        ("published", True),
        ("superseded", False),
        ("rejected", False),
        ("archived", False),
    ],
)
def test_state_has_published_decision_by_status(
    decision_status: str, expected_published: bool
) -> None:
    facts = make_full_facts(decision_status=decision_status)
    state = _state(facts)
    assert state.has_published_decision is expected_published


@pytest.mark.parametrize(
    "kwargs,expected_level",
    [
        ({}, "ready"),
        ({"risk_outcome": "rejected"}, "not_ready"),
        ({"validation_outcome": "conditionally_validated"}, "ready_with_warnings"),
        ({"allocation_status": "draft"}, "limited"),
    ],
)
def test_state_readiness_level_by_scenario(
    kwargs: dict[str, str], expected_level: str
) -> None:
    facts = make_full_facts(**kwargs)  # type: ignore[arg-type]
    state = _state(facts)
    assert state.readiness_level == expected_level


def test_state_alert_counts_for_empty_facts() -> None:
    state = _state(make_empty_facts())
    assert state.active_critical_alert_count >= 3
    assert state.active_warning_alert_count >= 1


def test_state_current_allocation_set_version_reflects_custom_version() -> None:
    facts = make_full_facts()
    assert facts.allocation_set is not None
    updated_set = replace(facts.allocation_set, version=7)
    facts = replace(facts, allocation_set=updated_set)
    state = _state(facts)
    assert state.current_allocation_set_version == 7


def test_state_is_operator_state_instance() -> None:
    state = _state(make_full_facts())
    assert isinstance(state, OperatorState)


def test_state_active_alert_counts_zero_for_fully_clean_facts() -> None:
    state = _state(make_full_facts())
    assert state.active_critical_alert_count == 0
    assert state.active_warning_alert_count == 0


# --- full cross-product: state.readiness_level never diverges from a direct computation --------


@pytest.mark.parametrize(
    "risk_outcome,validation_outcome,allocation_status,decision_status",
    list(
        itertools.product(
            ("approved", "approved_with_warnings", "rejected"),
            ("validated", "conditionally_validated", "rejected"),
            ("draft", "published"),
            ("approved", "published"),
        )
    ),
)
def test_state_readiness_level_consistent_across_cross_product(
    risk_outcome: str,
    validation_outcome: str,
    allocation_status: str,
    decision_status: str,
) -> None:
    facts = make_full_facts(
        risk_outcome=risk_outcome,
        validation_outcome=validation_outcome,
        allocation_status=allocation_status,
        decision_status=decision_status,
    )
    state = _state(facts)
    direct = compute_operator_readiness(facts, as_of=facts.as_of)
    assert state.readiness_level == direct.level
