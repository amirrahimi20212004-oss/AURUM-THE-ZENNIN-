"""`operator.operator_intelligence.plan` tests -- pure, no database."""

import itertools
from dataclasses import replace

import pytest

from aurum_core.operator.operator_intelligence.alerts import detect_operator_alerts
from aurum_core.operator.operator_intelligence.plan import build_daily_operator_plan
from aurum_core.operator.operator_intelligence.readiness import (
    compute_operator_readiness,
)
from support.operator_intelligence_fixtures import (
    NOW,
    make_empty_facts,
    make_full_facts,
)


def test_plan_as_of_matches_facts() -> None:
    facts = make_full_facts()
    plan = build_daily_operator_plan(facts)
    assert plan.as_of == NOW


def test_plan_published_opportunities_matches_overview() -> None:
    facts = make_full_facts()
    plan = build_daily_operator_plan(facts)
    assert (
        plan.published_opportunities
        == plan.opportunity_overview.published_opportunities
    )


def test_plan_readiness_matches_facts_state() -> None:
    facts = make_full_facts()
    plan = build_daily_operator_plan(facts)
    assert plan.readiness.level == "ready"


def test_plan_known_constraints_matches_facts() -> None:
    facts = make_full_facts()
    plan = build_daily_operator_plan(facts)
    assert plan.known_constraints == facts.allocation_constraints


def test_plan_outstanding_warnings_empty_when_clean() -> None:
    facts = make_full_facts()
    plan = build_daily_operator_plan(facts)
    assert plan.outstanding_warnings == ()


def test_plan_outstanding_warnings_populated_when_issues_exist() -> None:
    facts = make_full_facts(risk_outcome="rejected")
    plan = build_daily_operator_plan(facts)
    assert len(plan.outstanding_warnings) > 0
    assert all(w.severity in ("warning", "critical") for w in plan.outstanding_warnings)


def test_plan_for_empty_facts_has_not_ready_readiness() -> None:
    plan = build_daily_operator_plan(make_empty_facts())
    assert plan.readiness.level == "not_ready"
    assert plan.published_opportunities == ()


def test_plan_outstanding_warnings_excludes_info_severity_only_by_construction() -> (
    None
):
    facts = make_full_facts(decision_status="approved")
    plan = build_daily_operator_plan(facts)
    assert all(w.severity != "info" for w in plan.outstanding_warnings)


# --- extended boundary / combinatorial coverage -------------------------------------------------


@pytest.mark.parametrize(
    "kwargs,expected_readiness_level",
    [
        ({}, "ready"),
        ({"risk_outcome": "rejected"}, "not_ready"),
        ({"validation_outcome": "rejected"}, "limited"),
        ({"allocation_status": "draft"}, "limited"),
        ({"decision_status": "approved"}, "limited"),
    ],
)
def test_plan_readiness_reflects_facts_dimension(
    kwargs: dict[str, str], expected_readiness_level: str
) -> None:
    facts = make_full_facts(**kwargs)  # type: ignore[arg-type]
    plan = build_daily_operator_plan(facts)
    assert plan.readiness.level == expected_readiness_level


def test_plan_outstanding_warnings_is_subset_of_all_alerts() -> None:
    facts = make_full_facts(risk_outcome="approved_with_warnings")
    plan = build_daily_operator_plan(facts)
    all_alerts = detect_operator_alerts(facts, plan.readiness)
    assert set(plan.outstanding_warnings) <= set(all_alerts)


def test_plan_outstanding_warnings_excludes_nothing_when_all_are_warning_or_critical() -> (
    None
):
    facts = make_full_facts(risk_outcome="rejected")
    plan = build_daily_operator_plan(facts)
    all_alerts = detect_operator_alerts(facts, plan.readiness)
    assert len(plan.outstanding_warnings) == len(all_alerts)


def test_plan_opportunity_overview_total_considered_matches_allocation_set() -> None:
    facts = make_full_facts()
    plan = build_daily_operator_plan(facts)
    assert facts.allocation_set is not None
    assert (
        plan.opportunity_overview.total_considered
        == facts.allocation_set.total_opportunities_considered
    )


def test_plan_published_opportunities_empty_when_allocations_empty() -> None:
    facts = make_full_facts()
    stripped = replace(facts, allocations=())
    plan = build_daily_operator_plan(stripped)
    assert plan.published_opportunities == ()


def test_plan_readiness_matches_compute_operator_readiness_directly() -> None:
    facts = make_full_facts(validation_outcome="conditionally_validated")
    plan = build_daily_operator_plan(facts)
    direct = compute_operator_readiness(facts, as_of=facts.as_of)
    assert plan.readiness == direct


@pytest.mark.parametrize("include_second_opportunity", [False, True])
def test_plan_published_opportunities_count_matches_allocations(
    include_second_opportunity: bool,
) -> None:
    facts = make_full_facts(include_second_opportunity=include_second_opportunity)
    plan = build_daily_operator_plan(facts)
    assert len(plan.published_opportunities) == len(facts.allocations)


def test_plan_outstanding_warnings_severity_never_info() -> None:
    facts = make_full_facts()
    stripped_risk = replace(facts, risk_decision=None, risk_review=None)
    plan = build_daily_operator_plan(stripped_risk)
    assert all(w.severity != "info" for w in plan.outstanding_warnings)


# --- full cross-product: plan.readiness never diverges from a direct computation ---------------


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
def test_plan_readiness_consistent_with_direct_computation_across_cross_product(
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
    plan = build_daily_operator_plan(facts)
    direct = compute_operator_readiness(facts, as_of=facts.as_of)
    assert plan.readiness == direct
