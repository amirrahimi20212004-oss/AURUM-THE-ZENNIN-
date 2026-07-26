"""`operator.operator_intelligence.summary` tests -- pure, no database."""

import itertools

import pytest

from aurum_core.operator.operator_intelligence.alerts import (
    OperatorAlert,
    detect_operator_alerts,
)
from aurum_core.operator.operator_intelligence.plan import build_daily_operator_plan
from aurum_core.operator.operator_intelligence.summary import (
    OperatorSummary,
    build_operator_digest,
    build_operator_summary,
)
from support.operator_intelligence_fixtures import (
    NOW,
    make_empty_facts,
    make_full_facts,
)


def test_summary_readiness_level_matches_plan() -> None:
    facts = make_full_facts()
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    assert digest.summary.readiness_level == plan.readiness.level


def test_summary_published_opportunity_count_matches_plan() -> None:
    facts = make_full_facts()
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    assert digest.summary.published_opportunity_count == len(
        plan.published_opportunities
    )


def test_summary_critical_and_warning_counts_match_alerts() -> None:
    facts = make_full_facts(risk_outcome="rejected")
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    critical_from_alerts = sum(1 for a in digest.alerts if a.severity == "critical")
    warning_from_alerts = sum(1 for a in digest.alerts if a.severity == "warning")
    assert digest.summary.critical_alert_count == critical_from_alerts
    assert digest.summary.warning_alert_count == warning_from_alerts


def test_summary_headline_contains_readiness_level() -> None:
    facts = make_full_facts()
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    assert plan.readiness.level in digest.summary.headline


def test_summary_headline_contains_counts() -> None:
    facts = make_full_facts()
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    assert "0 critical" in digest.summary.headline


def test_build_operator_summary_directly() -> None:
    facts = make_full_facts()
    plan = build_daily_operator_plan(facts)
    alerts = ()
    summary = build_operator_summary(facts, plan=plan, alerts=alerts)
    assert summary.critical_alert_count == 0
    assert summary.warning_alert_count == 0
    assert summary.as_of == NOW


def test_digest_alerts_matches_detect_operator_alerts() -> None:
    facts = make_full_facts(validation_outcome="rejected")
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    assert len(digest.alerts) > 0


def test_digest_for_empty_facts_has_many_critical_alerts() -> None:
    plan = build_daily_operator_plan(make_empty_facts())
    digest = build_operator_digest(make_empty_facts(), plan=plan)
    assert digest.summary.critical_alert_count >= 3


def test_digest_plan_matches_input_plan() -> None:
    facts = make_full_facts()
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    assert digest.plan is plan


def test_digest_as_of_matches_facts() -> None:
    facts = make_full_facts()
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    assert digest.as_of == facts.as_of


# --- extended boundary / combinatorial coverage -------------------------------------------------


@pytest.mark.parametrize(
    "kwargs,expected_critical,expected_warning",
    [
        ({}, 0, 0),
        ({"risk_outcome": "rejected"}, 1, 0),
        ({"risk_outcome": "approved_with_warnings"}, 0, 1),
        ({"validation_outcome": "rejected"}, 1, 0),
        ({"validation_outcome": "conditionally_validated"}, 0, 1),
        ({"include_validation": False}, 1, 1),
        ({"allocation_status": "draft"}, 0, 1),
        ({"decision_status": "approved"}, 0, 1),
    ],
)
def test_summary_counts_by_scenario(
    kwargs: dict[str, bool | str], expected_critical: int, expected_warning: int
) -> None:
    facts = make_full_facts(**kwargs)  # type: ignore[arg-type]
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    assert digest.summary.critical_alert_count == expected_critical
    assert digest.summary.warning_alert_count == expected_warning


def test_summary_headline_format_exact() -> None:
    facts = make_full_facts()
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    assert digest.summary.headline == (
        "ready: 1 published opportunity(ies), 0 critical alert(s), 0 warning(s)."
    )


def test_summary_published_opportunity_count_for_two_opportunities() -> None:
    facts = make_full_facts(include_second_opportunity=True)
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    assert digest.summary.published_opportunity_count == 2


def test_build_operator_summary_with_supplied_alerts_not_recomputed() -> None:
    facts = make_full_facts()
    plan = build_daily_operator_plan(facts)
    fake_alert = OperatorAlert(
        alert_type="synthetic",
        severity="critical",
        message="synthetic alert for direct-call test",
        reference_id=None,
    )
    summary = build_operator_summary(facts, plan=plan, alerts=(fake_alert,))
    assert summary.critical_alert_count == 1
    assert "1 critical" in summary.headline


def test_digest_alerts_for_empty_facts_matches_detect_operator_alerts_directly() -> (
    None
):
    facts = make_empty_facts()
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    direct = detect_operator_alerts(facts, plan.readiness)
    assert digest.alerts == direct


def test_digest_summary_is_operator_summary_instance() -> None:
    facts = make_full_facts()
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    assert isinstance(digest.summary, OperatorSummary)


# --- full cross-product: summary.readiness_level never diverges from plan.readiness.level ------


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
def test_summary_readiness_level_consistent_across_cross_product(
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
    digest = build_operator_digest(facts, plan=plan)
    assert digest.summary.readiness_level == plan.readiness.level
