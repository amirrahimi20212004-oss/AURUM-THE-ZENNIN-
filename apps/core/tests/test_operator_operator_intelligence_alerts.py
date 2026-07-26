"""`operator.operator_intelligence.alerts` tests -- pure, no database."""

import itertools
from dataclasses import replace
from datetime import timedelta

import pytest

from aurum_core.operator.operator_intelligence.alerts import (
    ALL_OPERATOR_ALERT_SEVERITIES,
    KNOWN_OPERATOR_ALERT_TYPES,
    OperatorAlert,
    detect_operator_alerts,
)
from aurum_core.operator.operator_intelligence.facts import (
    OperatorEvidenceInput,
    OperatorFacts,
)
from aurum_core.operator.operator_intelligence.readiness import (
    compute_operator_readiness,
)
from support.operator_intelligence_fixtures import (
    NOW,
    make_allocation,
    make_allocation_set,
    make_edge,
    make_empty_facts,
    make_full_facts,
    make_opportunity,
    make_risk_decision,
    make_risk_review,
    make_risk_violation,
    make_validation_study,
)


def _alerts_for(facts: OperatorFacts) -> tuple[OperatorAlert, ...]:
    readiness = compute_operator_readiness(facts, as_of=NOW)
    return detect_operator_alerts(facts, readiness)


def test_all_three_alert_severities_registered() -> None:
    assert {"info", "warning", "critical"} == ALL_OPERATOR_ALERT_SEVERITIES


def test_known_alert_types_nonempty() -> None:
    assert len(KNOWN_OPERATOR_ALERT_TYPES) >= 10


def test_no_allocation_set_alert_when_facts_empty() -> None:
    alerts = _alerts_for(make_empty_facts())
    types = {a.alert_type for a in alerts}
    assert "no_allocation_set" in types
    assert "no_risk_review" in types
    assert "no_decision" in types


def test_no_allocation_set_alert_is_critical() -> None:
    alerts = _alerts_for(make_empty_facts())
    alert = next(a for a in alerts if a.alert_type == "no_allocation_set")
    assert alert.severity == "critical"


def test_allocation_not_published_alert_when_draft() -> None:
    facts = make_full_facts(allocation_status="draft")
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert "allocation_not_published" in types


def test_no_allocation_not_published_alert_when_published() -> None:
    facts = make_full_facts(allocation_status="published")
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert "allocation_not_published" not in types


def test_risk_review_rejected_alert_is_critical() -> None:
    facts = make_full_facts(risk_outcome="rejected")
    assert facts.risk_review is not None
    alerts = _alerts_for(facts)
    alert = next(a for a in alerts if a.alert_type == "risk_review_rejected")
    assert alert.severity == "critical"
    assert alert.reference_id == facts.risk_review.risk_review_id


def test_risk_review_has_warnings_alert_when_approved_with_warnings() -> None:
    facts = make_full_facts(risk_outcome="approved_with_warnings")
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert "risk_review_has_warnings" in types
    assert "risk_review_rejected" not in types


def test_no_risk_alert_when_risk_approved_cleanly() -> None:
    facts = make_full_facts(risk_outcome="approved")
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert "risk_review_rejected" not in types
    assert "risk_review_has_warnings" not in types
    assert "no_risk_review" not in types


def test_no_decision_alert_when_decision_missing() -> None:
    edge_facts = make_full_facts()
    stripped = OperatorFacts(
        as_of=edge_facts.as_of,
        allocation_set=edge_facts.allocation_set,
        allocations=edge_facts.allocations,
        allocation_constraints=edge_facts.allocation_constraints,
        risk_review=edge_facts.risk_review,
        risk_violations=edge_facts.risk_violations,
        risk_decision=edge_facts.risk_decision,
        decision=None,
        opportunities=edge_facts.opportunities,
        opportunity_rankings=edge_facts.opportunity_rankings,
        edges=edge_facts.edges,
        edge_health=edge_facts.edge_health,
        opportunity_validations=edge_facts.opportunity_validations,
        evidence=edge_facts.evidence,
    )
    alerts = _alerts_for(stripped)
    types = {a.alert_type for a in alerts}
    assert "no_decision" in types


def test_decision_not_published_alert_when_approved_only() -> None:
    facts = make_full_facts(decision_status="approved")
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert "decision_not_published" in types


def test_decision_rejected_alert_is_critical() -> None:
    facts = make_full_facts(decision_outcome="rejected", decision_status="published")
    alerts = _alerts_for(facts)
    alert = next(a for a in alerts if a.alert_type == "decision_rejected")
    assert alert.severity == "critical"


def test_no_decision_alerts_when_decision_published_and_approved() -> None:
    facts = make_full_facts(decision_status="published", decision_outcome="approved")
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert "decision_not_published" not in types
    assert "decision_rejected" not in types
    assert "no_decision" not in types


def test_validation_missing_alert_per_opportunity() -> None:
    facts = make_full_facts(include_validation=False)
    alerts = _alerts_for(facts)
    missing_alerts = [a for a in alerts if a.alert_type == "validation_missing"]
    assert len(missing_alerts) == 1
    assert missing_alerts[0].severity == "warning"


def test_validation_rejected_alert_is_critical() -> None:
    facts = make_full_facts(validation_outcome="rejected")
    alerts = _alerts_for(facts)
    alert = next(a for a in alerts if a.alert_type == "validation_rejected")
    assert alert.severity == "critical"


def test_validation_conditionally_validated_alert_is_warning() -> None:
    facts = make_full_facts(validation_outcome="conditionally_validated")
    alerts = _alerts_for(facts)
    alert = next(
        a for a in alerts if a.alert_type == "validation_conditionally_validated"
    )
    assert alert.severity == "warning"


def test_no_validation_alert_when_fully_validated() -> None:
    facts = make_full_facts(validation_outcome="validated")
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert "validation_missing" not in types
    assert "validation_rejected" not in types
    assert "validation_conditionally_validated" not in types


def test_validation_coverage_critical_alert_when_all_missing() -> None:
    facts = make_full_facts(include_validation=False)
    alerts = _alerts_for(facts)
    alert = next(a for a in alerts if a.alert_type == "validation_coverage_critical")
    assert alert.severity == "critical"


def test_no_validation_coverage_critical_when_partial_coverage() -> None:
    facts = make_full_facts(include_second_opportunity=True, include_validation=True)
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert "validation_coverage_critical" not in types


def test_market_context_stale_alert_when_no_evidence() -> None:
    alerts = _alerts_for(make_empty_facts())
    types = {a.alert_type for a in alerts}
    assert "market_context_stale" in types


def test_no_market_context_stale_alert_when_regime_present() -> None:
    facts = make_full_facts()
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert "market_context_stale" not in types


def test_research_activity_not_ready_alert_when_no_opportunities() -> None:
    alerts = _alerts_for(make_empty_facts())
    alert = next(a for a in alerts if a.alert_type == "research_activity_not_ready")
    assert alert.severity == "critical"


def test_no_research_activity_alert_when_opportunities_exist() -> None:
    facts = make_full_facts()
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert "research_activity_not_ready" not in types


def test_detect_operator_alerts_returns_empty_for_fully_clean_facts() -> None:
    facts = make_full_facts()
    alerts = _alerts_for(facts)
    assert alerts == ()


def test_critical_risk_violation_alert_references_violation_id() -> None:
    edge = make_edge()
    opportunity = make_opportunity(edge_id=edge.edge_id)
    allocation_set = make_allocation_set()
    allocation = make_allocation(
        allocation_set_id=allocation_set.allocation_set_id,
        opportunity_id=opportunity.opportunity_id,
        edge_id=edge.edge_id,
    )
    risk_review = make_risk_review(allocation_set_id=allocation_set.allocation_set_id)
    risk_decision = make_risk_decision(risk_review_id=risk_review.risk_review_id)
    violation = make_risk_violation(
        risk_review_id=risk_review.risk_review_id, severity="critical"
    )
    facts = OperatorFacts(
        as_of=NOW,
        allocation_set=allocation_set,
        allocations=(allocation,),
        allocation_constraints=(),
        risk_review=risk_review,
        risk_violations=(violation,),
        risk_decision=risk_decision,
        decision=None,
        opportunities={opportunity.opportunity_id: opportunity},
        opportunity_rankings={},
        edges={edge.edge_id: edge},
        edge_health={},
        opportunity_validations={},
        evidence=OperatorEvidenceInput(),
    )
    alerts = _alerts_for(facts)
    alert = next(a for a in alerts if a.alert_type == "critical_risk_violation")
    assert alert.reference_id == violation.risk_violation_id


# --- extended boundary / combinatorial coverage -------------------------------------------------


def test_known_operator_alert_types_exact_membership() -> None:
    assert {
        "no_allocation_set",
        "allocation_not_published",
        "no_risk_review",
        "risk_review_rejected",
        "risk_review_has_warnings",
        "critical_risk_violation",
        "no_decision",
        "decision_not_published",
        "decision_rejected",
        "validation_missing",
        "validation_rejected",
        "validation_conditionally_validated",
        "validation_coverage_critical",
        "market_context_stale",
        "research_activity_not_ready",
    } == KNOWN_OPERATOR_ALERT_TYPES


@pytest.mark.parametrize(
    "allocation_status,expect_alert",
    [
        ("draft", True),
        ("calculated", True),
        ("published", False),
        ("superseded", False),
        ("archived", True),
    ],
)
def test_allocation_not_published_alert_by_status(
    allocation_status: str, expect_alert: bool
) -> None:
    facts = make_full_facts(allocation_status=allocation_status)
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert ("allocation_not_published" in types) is expect_alert


@pytest.mark.parametrize(
    "decision_status,expect_not_published_alert",
    [
        ("draft", True),
        ("evaluated", True),
        ("approved", True),
        ("published", False),
        ("superseded", True),
        ("rejected", True),
        ("archived", True),
    ],
)
def test_decision_not_published_alert_by_status(
    decision_status: str, expect_not_published_alert: bool
) -> None:
    facts = make_full_facts(decision_status=decision_status)
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert ("decision_not_published" in types) is expect_not_published_alert


def test_decision_rejected_alert_fires_even_when_published() -> None:
    facts = make_full_facts(decision_status="published", decision_outcome="rejected")
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert "decision_rejected" in types
    assert "decision_not_published" not in types


def test_decision_rejected_alert_message_references_reasoning() -> None:
    facts = make_full_facts(decision_status="published", decision_outcome="rejected")
    assert facts.decision is not None
    alerts = _alerts_for(facts)
    alert = next(a for a in alerts if a.alert_type == "decision_rejected")
    assert facts.decision.reasoning in alert.message
    assert alert.reference_id == facts.decision.decision_id


def test_no_decision_alert_reference_id_is_none() -> None:
    alerts = _alerts_for(make_empty_facts())
    alert = next(a for a in alerts if a.alert_type == "no_decision")
    assert alert.reference_id is None


def test_no_risk_review_alert_reference_id_is_none() -> None:
    alerts = _alerts_for(make_empty_facts())
    alert = next(a for a in alerts if a.alert_type == "no_risk_review")
    assert alert.reference_id is None


@pytest.mark.parametrize(
    "risk_outcome", ["approved", "approved_with_warnings", "rejected"]
)
def test_no_risk_review_alert_absent_whenever_review_exists(risk_outcome: str) -> None:
    facts = make_full_facts(risk_outcome=risk_outcome)
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert "no_risk_review" not in types


def test_risk_review_rejected_message_references_reasoning() -> None:
    facts = make_full_facts(risk_outcome="rejected")
    assert facts.risk_decision is not None
    alerts = _alerts_for(facts)
    alert = next(a for a in alerts if a.alert_type == "risk_review_rejected")
    assert facts.risk_decision.reasoning in alert.message


def test_risk_review_has_warnings_message_references_reasoning() -> None:
    facts = make_full_facts(risk_outcome="approved_with_warnings")
    assert facts.risk_decision is not None
    alerts = _alerts_for(facts)
    alert = next(a for a in alerts if a.alert_type == "risk_review_has_warnings")
    assert facts.risk_decision.reasoning in alert.message


def test_two_critical_risk_violations_produce_two_alerts_with_distinct_ids() -> None:
    facts = make_full_facts()
    assert facts.risk_review is not None
    first = make_risk_violation(
        risk_review_id=facts.risk_review.risk_review_id, severity="critical"
    )
    second = make_risk_violation(
        risk_review_id=facts.risk_review.risk_review_id, severity="critical"
    )
    facts = replace(facts, risk_violations=(first, second))
    alerts = _alerts_for(facts)
    critical_violation_alerts = [
        a for a in alerts if a.alert_type == "critical_risk_violation"
    ]
    assert len(critical_violation_alerts) == 2
    reference_ids = {a.reference_id for a in critical_violation_alerts}
    assert reference_ids == {first.risk_violation_id, second.risk_violation_id}


def test_warning_risk_violation_produces_no_critical_alert() -> None:
    facts = make_full_facts()
    assert facts.risk_review is not None
    warning = make_risk_violation(
        risk_review_id=facts.risk_review.risk_review_id, severity="warning"
    )
    facts = replace(facts, risk_violations=(warning,))
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert "critical_risk_violation" not in types


@pytest.mark.parametrize(
    "second_outcome,expected_types",
    [
        ("validated", frozenset()),
        ("rejected", frozenset({"validation_rejected"})),
        (
            "conditionally_validated",
            frozenset({"validation_conditionally_validated"}),
        ),
    ],
)
def test_validation_alert_types_for_second_opportunity(
    second_outcome: str, expected_types: frozenset[str]
) -> None:
    facts = make_full_facts(
        include_second_opportunity=True, validation_outcome="validated"
    )
    opportunity_ids = list(facts.opportunities.keys())
    updated = dict(facts.opportunity_validations)
    updated[opportunity_ids[1]] = make_validation_study(
        target_id=opportunity_ids[1], outcome=second_outcome
    )
    facts = replace(facts, opportunity_validations=updated)
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert expected_types <= types


def test_validation_missing_alert_count_for_two_opportunities_both_missing() -> None:
    facts = make_full_facts(include_second_opportunity=True, include_validation=False)
    alerts = _alerts_for(facts)
    missing_alerts = [a for a in alerts if a.alert_type == "validation_missing"]
    assert len(missing_alerts) == 2
    reference_ids = {a.reference_id for a in missing_alerts}
    assert reference_ids == set(facts.opportunities.keys())


def test_validation_missing_message_references_opportunity_id() -> None:
    facts = make_full_facts(include_validation=False)
    opportunity_id = next(iter(facts.opportunities))
    alerts = _alerts_for(facts)
    alert = next(a for a in alerts if a.alert_type == "validation_missing")
    assert opportunity_id in alert.message


def test_validation_rejected_message_references_opportunity_and_study_id() -> None:
    facts = make_full_facts(validation_outcome="rejected")
    opportunity_id = next(iter(facts.opportunities))
    study = facts.opportunity_validations[opportunity_id]
    alerts = _alerts_for(facts)
    alert = next(a for a in alerts if a.alert_type == "validation_rejected")
    assert opportunity_id in alert.message
    assert study.validation_study_id in alert.message
    assert alert.reference_id == study.validation_study_id


def test_validation_conditionally_validated_message_references_ids() -> None:
    facts = make_full_facts(validation_outcome="conditionally_validated")
    opportunity_id = next(iter(facts.opportunities))
    study = facts.opportunity_validations[opportunity_id]
    alerts = _alerts_for(facts)
    alert = next(
        a for a in alerts if a.alert_type == "validation_conditionally_validated"
    )
    assert opportunity_id in alert.message
    assert alert.reference_id == study.validation_study_id


def test_validation_coverage_critical_absent_when_only_partially_rejected_not_missing() -> (
    None
):
    facts = make_full_facts(
        include_second_opportunity=True, validation_outcome="validated"
    )
    opportunity_ids = list(facts.opportunities.keys())
    updated = dict(facts.opportunity_validations)
    updated[opportunity_ids[1]] = make_validation_study(
        target_id=opportunity_ids[1], outcome="rejected"
    )
    facts = replace(facts, opportunity_validations=updated)
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert "validation_coverage_critical" not in types
    assert "validation_rejected" in types


def test_market_context_stale_absent_at_exact_ceiling() -> None:
    evidence = OperatorEvidenceInput(market_data_freshness_minutes=60)
    facts = make_full_facts(evidence=evidence)
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert "market_context_stale" not in types


def test_market_context_stale_present_just_past_ceiling() -> None:
    evidence = OperatorEvidenceInput(market_data_freshness_minutes=61)
    facts = make_full_facts(evidence=evidence)
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert "market_context_stale" in types


def test_research_activity_not_ready_alert_fires_when_stale() -> None:
    facts = make_full_facts()
    readiness = compute_operator_readiness(facts, as_of=NOW + timedelta(days=365))
    alerts = detect_operator_alerts(facts, readiness)
    types = {a.alert_type for a in alerts}
    assert "research_activity_not_ready" in types


def test_empty_facts_produce_exactly_six_alerts_with_expected_severities() -> None:
    """Empty facts have zero opportunities, so `validation` readiness is
    itself `not_ready` (`not facts.opportunities`) -- `validation_coverage_critical`
    fires alongside the other five "nothing exists yet" alerts."""
    alerts = _alerts_for(make_empty_facts())
    types_and_severities = {(a.alert_type, a.severity) for a in alerts}
    assert types_and_severities == {
        ("no_allocation_set", "critical"),
        ("no_risk_review", "critical"),
        ("no_decision", "critical"),
        ("validation_coverage_critical", "critical"),
        ("market_context_stale", "warning"),
        ("research_activity_not_ready", "critical"),
    }


@pytest.mark.parametrize(
    "kwargs",
    [
        {},
        {"risk_outcome": "rejected"},
        {"validation_outcome": "rejected"},
        {"decision_status": "approved"},
        {"allocation_status": "draft"},
        {"include_validation": False},
        {"include_second_opportunity": True},
    ],
)
def test_every_alert_has_valid_severity_and_nonempty_type(
    kwargs: dict[str, bool | str]
) -> None:
    facts = make_full_facts(**kwargs)  # type: ignore[arg-type]
    alerts = _alerts_for(facts)
    for alert in alerts:
        assert alert.severity in ALL_OPERATOR_ALERT_SEVERITIES
        assert alert.alert_type
        assert alert.message


# --- full cross-product: every alert type's own trigger condition, independently reconstructed ---


@pytest.mark.parametrize(
    "strip_allocation_set,strip_risk_review,strip_decision",
    list(itertools.product([False, True], repeat=3)),
)
def test_alert_presence_combinatorial_for_missing_governance_pieces(
    strip_allocation_set: bool, strip_risk_review: bool, strip_decision: bool
) -> None:
    facts = make_full_facts()
    if strip_allocation_set:
        facts = replace(facts, allocation_set=None, allocations=())
    if strip_risk_review:
        facts = replace(facts, risk_review=None, risk_decision=None, risk_violations=())
    if strip_decision:
        facts = replace(facts, decision=None)
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}
    assert ("no_allocation_set" in types) is strip_allocation_set
    assert ("no_risk_review" in types) is strip_risk_review
    assert ("no_decision" in types) is strip_decision


_RISK_OUTCOMES = ("approved", "approved_with_warnings", "rejected")
_VALIDATION_OUTCOMES = ("validated", "conditionally_validated", "rejected")
_ALLOCATION_STATUSES = ("draft", "published")
_DECISION_STATUSES = ("approved", "published")


@pytest.mark.parametrize(
    "risk_outcome,validation_outcome,allocation_status,decision_status",
    list(
        itertools.product(
            _RISK_OUTCOMES,
            _VALIDATION_OUTCOMES,
            _ALLOCATION_STATUSES,
            _DECISION_STATUSES,
        )
    ),
)
def test_alerts_full_cross_product_matches_independently_derived_types(
    risk_outcome: str,
    validation_outcome: str,
    allocation_status: str,
    decision_status: str,
) -> None:
    """Independently reconstructs the expected alert-type set from each
    knob's own known trigger condition, covering all 36 points of the
    (risk x validation x allocation x decision) space in one pass --
    catches any hidden coupling between checks that isolated tests would
    miss."""
    facts = make_full_facts(
        risk_outcome=risk_outcome,
        validation_outcome=validation_outcome,
        allocation_status=allocation_status,
        decision_status=decision_status,
    )
    alerts = _alerts_for(facts)
    types = {a.alert_type for a in alerts}

    expected: set[str] = set()
    if allocation_status == "draft":
        expected.add("allocation_not_published")
    if risk_outcome == "rejected":
        expected.add("risk_review_rejected")
    elif risk_outcome == "approved_with_warnings":
        expected.add("risk_review_has_warnings")
    if decision_status != "published":
        expected.add("decision_not_published")
    if validation_outcome == "rejected":
        expected.add("validation_rejected")
    elif validation_outcome == "conditionally_validated":
        expected.add("validation_conditionally_validated")
    assert types == expected
