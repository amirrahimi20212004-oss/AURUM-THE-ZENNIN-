"""`operator.operator_intelligence.readiness` tests -- pure, no
database. Every `OperatorFacts` here is hand-built via `support
.operator_intelligence_fixtures` -- no DB round-trip is needed to
exercise the readiness engine's own closed-form logic.
"""

import itertools
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import pytest

from aurum_core.operator.operator_intelligence.facts import (
    OperatorEvidenceInput,
    OperatorFacts,
)
from aurum_core.operator.operator_intelligence.readiness import (
    ALL_OPERATOR_READINESS_LEVELS,
    compute_market_readiness,
    compute_operator_readiness,
    compute_portfolio_readiness,
    compute_research_readiness,
    compute_risk_readiness,
    compute_validation_readiness,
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

D = Decimal


def test_all_four_readiness_levels_registered() -> None:
    assert {
        "ready",
        "ready_with_warnings",
        "limited",
        "not_ready",
    } == ALL_OPERATOR_READINESS_LEVELS


# --- compute_research_readiness -------------------------------------------------


def test_research_readiness_not_ready_when_no_opportunities() -> None:
    view = compute_research_readiness(make_empty_facts(), as_of=NOW)
    assert view.level == "not_ready"
    assert view.opportunity_count == 0


def test_research_readiness_ready_when_fully_ranked() -> None:
    view = compute_research_readiness(make_full_facts(), as_of=NOW)
    assert view.level == "ready"
    assert view.opportunity_count == 1
    assert view.ranked_opportunity_count == 1


def test_research_readiness_limited_when_missing_ranking() -> None:
    facts = make_full_facts(include_ranking=False)
    view = compute_research_readiness(facts, as_of=NOW)
    assert view.level == "limited"


def test_research_readiness_not_ready_when_activity_stale() -> None:
    facts = make_full_facts()
    far_future = NOW + timedelta(days=365)
    view = compute_research_readiness(facts, as_of=far_future)
    assert view.level == "not_ready"


def test_research_readiness_latest_activity_matches_max_created_at() -> None:
    facts = make_full_facts()
    view = compute_research_readiness(facts, as_of=NOW)
    assert view.latest_activity_at == NOW


def test_research_readiness_latest_activity_none_when_empty() -> None:
    view = compute_research_readiness(make_empty_facts(), as_of=NOW)
    assert view.latest_activity_at is None


def test_research_readiness_edge_count_reflects_edges() -> None:
    facts = make_full_facts(include_second_opportunity=True)
    view = compute_research_readiness(facts, as_of=NOW)
    assert view.edge_count == 2
    assert view.opportunity_count == 2


# --- compute_validation_readiness -------------------------------------------------


def test_validation_readiness_not_ready_when_no_opportunities() -> None:
    view = compute_validation_readiness(make_empty_facts())
    assert view.level == "not_ready"


def test_validation_readiness_not_ready_when_all_missing() -> None:
    facts = make_full_facts(include_validation=False)
    view = compute_validation_readiness(facts)
    assert view.level == "not_ready"
    assert view.missing_count == 1


def test_validation_readiness_ready_when_all_validated() -> None:
    facts = make_full_facts(validation_outcome="validated")
    view = compute_validation_readiness(facts)
    assert view.level == "ready"
    assert view.validated_count == 1


def test_validation_readiness_ready_with_warnings_when_conditional() -> None:
    facts = make_full_facts(validation_outcome="conditionally_validated")
    view = compute_validation_readiness(facts)
    assert view.level == "ready_with_warnings"
    assert view.conditionally_validated_count == 1


def test_validation_readiness_limited_when_rejected() -> None:
    facts = make_full_facts(validation_outcome="rejected")
    view = compute_validation_readiness(facts)
    assert view.level == "limited"
    assert view.rejected_count == 1


def test_validation_readiness_limited_when_partial_coverage() -> None:
    facts = make_full_facts(include_second_opportunity=True, include_validation=True)
    # Force one opportunity to be missing by rebuilding with only one validated.
    opportunity_ids = list(facts.opportunities.keys())
    partial_validations = {
        opportunity_ids[0]: facts.opportunity_validations[opportunity_ids[0]]
    }
    partial_facts = OperatorFacts(
        as_of=facts.as_of,
        allocation_set=facts.allocation_set,
        allocations=facts.allocations,
        allocation_constraints=facts.allocation_constraints,
        risk_review=facts.risk_review,
        risk_violations=facts.risk_violations,
        risk_decision=facts.risk_decision,
        decision=facts.decision,
        opportunities=facts.opportunities,
        opportunity_rankings=facts.opportunity_rankings,
        edges=facts.edges,
        edge_health=facts.edge_health,
        opportunity_validations=partial_validations,
        evidence=facts.evidence,
    )
    view = compute_validation_readiness(partial_facts)
    assert view.level == "limited"
    assert view.missing_count == 1


# --- compute_risk_readiness -------------------------------------------------


def test_risk_readiness_not_ready_when_no_review() -> None:
    view = compute_risk_readiness(make_empty_facts())
    assert view.level == "not_ready"
    assert view.review_exists is False


def test_risk_readiness_ready_when_approved() -> None:
    facts = make_full_facts(risk_outcome="approved")
    view = compute_risk_readiness(facts)
    assert view.level == "ready"
    assert view.outcome == "approved"


def test_risk_readiness_ready_with_warnings_when_approved_with_warnings() -> None:
    facts = make_full_facts(risk_outcome="approved_with_warnings")
    view = compute_risk_readiness(facts)
    assert view.level == "ready_with_warnings"


def test_risk_readiness_not_ready_when_rejected() -> None:
    facts = make_full_facts(risk_outcome="rejected")
    view = compute_risk_readiness(facts)
    assert view.level == "not_ready"


def test_risk_readiness_not_ready_when_critical_violation() -> None:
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
    critical_violation = make_risk_violation(
        risk_review_id=risk_review.risk_review_id, severity="critical"
    )
    facts = OperatorFacts(
        as_of=NOW,
        allocation_set=allocation_set,
        allocations=(allocation,),
        allocation_constraints=(),
        risk_review=risk_review,
        risk_violations=(critical_violation,),
        risk_decision=risk_decision,
        decision=None,
        opportunities={opportunity.opportunity_id: opportunity},
        opportunity_rankings={},
        edges={edge.edge_id: edge},
        edge_health={},
        opportunity_validations={},
        evidence=OperatorEvidenceInput(),
    )
    view = compute_risk_readiness(facts)
    assert view.level == "not_ready"
    assert view.critical_violation_count == 1


def test_risk_readiness_violation_count_includes_noncritical() -> None:
    edge = make_edge()
    opportunity = make_opportunity(edge_id=edge.edge_id)
    allocation_set = make_allocation_set()
    risk_review = make_risk_review(allocation_set_id=allocation_set.allocation_set_id)
    risk_decision = make_risk_decision(
        risk_review_id=risk_review.risk_review_id, outcome="approved_with_warnings"
    )
    warning_violation = make_risk_violation(
        risk_review_id=risk_review.risk_review_id, severity="warning"
    )
    facts = OperatorFacts(
        as_of=NOW,
        allocation_set=allocation_set,
        allocations=(),
        allocation_constraints=(),
        risk_review=risk_review,
        risk_violations=(warning_violation,),
        risk_decision=risk_decision,
        decision=None,
        opportunities={opportunity.opportunity_id: opportunity},
        opportunity_rankings={},
        edges={edge.edge_id: edge},
        edge_health={},
        opportunity_validations={},
        evidence=OperatorEvidenceInput(),
    )
    view = compute_risk_readiness(facts)
    assert view.violation_count == 1
    assert view.critical_violation_count == 0
    assert view.level == "ready_with_warnings"


# --- compute_portfolio_readiness -------------------------------------------------


def test_portfolio_readiness_not_ready_when_no_allocation_set() -> None:
    view = compute_portfolio_readiness(make_empty_facts())
    assert view.level == "not_ready"
    assert view.allocation_set_exists is False


def test_portfolio_readiness_ready_when_published() -> None:
    facts = make_full_facts(allocation_status="published")
    view = compute_portfolio_readiness(facts)
    assert view.level == "ready"


def test_portfolio_readiness_ready_when_superseded() -> None:
    facts = make_full_facts(allocation_status="superseded")
    view = compute_portfolio_readiness(facts)
    assert view.level == "ready"


def test_portfolio_readiness_limited_when_draft() -> None:
    facts = make_full_facts(allocation_status="draft")
    view = compute_portfolio_readiness(facts)
    assert view.level == "limited"


def test_portfolio_readiness_limited_when_calculated() -> None:
    facts = make_full_facts(allocation_status="calculated")
    view = compute_portfolio_readiness(facts)
    assert view.level == "limited"


def test_portfolio_readiness_allocation_count_reflects_allocations() -> None:
    facts = make_full_facts()
    view = compute_portfolio_readiness(facts)
    assert view.allocation_count == 1


def test_portfolio_readiness_allocation_set_status_reflects_facts() -> None:
    facts = make_full_facts(allocation_status="published")
    view = compute_portfolio_readiness(facts)
    assert view.allocation_set_status == "published"


# --- compute_market_readiness -------------------------------------------------


def test_market_readiness_limited_when_no_evidence_at_all() -> None:
    view = compute_market_readiness(make_empty_facts())
    assert view.level == "limited"
    assert view.latest_regime_context is None
    assert view.market_data_freshness_minutes is None


def test_market_readiness_ready_when_regime_context_present() -> None:
    facts = make_full_facts()
    view = compute_market_readiness(facts)
    assert view.level == "ready"
    assert view.latest_regime_context == "trend"


def test_market_readiness_ready_with_warnings_when_feed_stale() -> None:
    evidence = OperatorEvidenceInput(market_data_freshness_minutes=120)
    facts = make_full_facts(evidence=evidence)
    view = compute_market_readiness(facts)
    assert view.level == "ready_with_warnings"
    assert view.market_data_freshness_minutes == 120


def test_market_readiness_ready_when_feed_fresh() -> None:
    evidence = OperatorEvidenceInput(market_data_freshness_minutes=5)
    facts = make_full_facts(evidence=evidence)
    view = compute_market_readiness(facts)
    assert view.level == "ready"


def test_market_readiness_ready_at_exact_ceiling_boundary() -> None:
    evidence = OperatorEvidenceInput(market_data_freshness_minutes=60)
    facts = make_full_facts(evidence=evidence)
    view = compute_market_readiness(facts)
    assert view.level == "ready"


# --- compute_operator_readiness (overall engine) -------------------------------------------------


def test_operator_readiness_ready_when_everything_clean() -> None:
    facts = make_full_facts()
    assessment = compute_operator_readiness(facts, as_of=NOW)
    assert assessment.level == "ready"
    assert assessment.decision_published is True
    assert "ready" in assessment.reasoning.lower()


def test_operator_readiness_not_ready_when_nothing_exists() -> None:
    assessment = compute_operator_readiness(make_empty_facts(), as_of=NOW)
    assert assessment.level == "not_ready"


def test_operator_readiness_limited_when_decision_not_published() -> None:
    facts = make_full_facts(decision_status="approved")
    assessment = compute_operator_readiness(facts, as_of=NOW)
    assert assessment.level == "limited"
    assert assessment.decision_published is False


def test_operator_readiness_takes_worst_dimension() -> None:
    facts = make_full_facts(risk_outcome="rejected")
    assessment = compute_operator_readiness(facts, as_of=NOW)
    assert assessment.level == "not_ready"
    assert assessment.risk.level == "not_ready"


def test_operator_readiness_reasoning_names_failing_dimensions() -> None:
    facts = make_full_facts(validation_outcome="rejected")
    assessment = compute_operator_readiness(facts, as_of=NOW)
    assert "validation" in assessment.reasoning


def test_operator_readiness_bundles_all_five_views() -> None:
    facts = make_full_facts()
    assessment = compute_operator_readiness(facts, as_of=NOW)
    assert assessment.research.level == "ready"
    assert assessment.validation.level == "ready"
    assert assessment.risk.level == "ready"
    assert assessment.portfolio.level == "ready"
    assert assessment.market.level == "ready"


def test_operator_readiness_ready_with_warnings_when_only_soft_warning() -> None:
    facts = make_full_facts(risk_outcome="approved_with_warnings")
    assessment = compute_operator_readiness(facts, as_of=NOW)
    assert assessment.level == "ready_with_warnings"


# --- extended boundary / combinatorial coverage -------------------------------------------------


@pytest.mark.parametrize(
    "risk_outcome,expected_level",
    [
        ("approved", "ready"),
        ("approved_with_warnings", "ready_with_warnings"),
        ("rejected", "not_ready"),
        ("some_unmodeled_outcome", "ready"),
    ],
)
def test_risk_readiness_level_by_outcome_parametrized(
    risk_outcome: str, expected_level: str
) -> None:
    facts = make_full_facts(risk_outcome=risk_outcome)
    view = compute_risk_readiness(facts)
    assert view.level == expected_level


def test_risk_readiness_not_ready_when_decision_missing_but_review_present() -> None:
    facts = make_full_facts()
    stripped = replace(facts, risk_decision=None)
    view = compute_risk_readiness(stripped)
    assert view.level == "not_ready"
    assert view.review_exists is False


def test_risk_readiness_critical_violation_overrides_approved_outcome() -> None:
    facts = make_full_facts(risk_outcome="approved")
    assert facts.risk_review is not None
    critical = make_risk_violation(
        risk_review_id=facts.risk_review.risk_review_id, severity="critical"
    )
    facts = replace(facts, risk_violations=(critical,))
    view = compute_risk_readiness(facts)
    assert view.level == "not_ready"
    assert view.critical_violation_count == 1


@pytest.mark.parametrize(
    "validation_outcome,expected_level",
    [
        ("validated", "ready"),
        ("conditionally_validated", "ready_with_warnings"),
        ("rejected", "limited"),
    ],
)
def test_validation_readiness_level_by_outcome_parametrized(
    validation_outcome: str, expected_level: str
) -> None:
    facts = make_full_facts(validation_outcome=validation_outcome)
    view = compute_validation_readiness(facts)
    assert view.level == expected_level


def test_validation_readiness_mixed_validated_and_rejected_is_limited() -> None:
    facts = make_full_facts(
        include_second_opportunity=True, validation_outcome="validated"
    )
    opportunity_ids = list(facts.opportunities.keys())
    updated = dict(facts.opportunity_validations)
    updated[opportunity_ids[1]] = make_validation_study(
        target_id=opportunity_ids[1], outcome="rejected"
    )
    facts = replace(facts, opportunity_validations=updated)
    view = compute_validation_readiness(facts)
    assert view.level == "limited"
    assert view.rejected_count == 1
    assert view.validated_count == 1


def test_validation_readiness_mixed_conditional_and_missing_is_limited() -> None:
    facts = make_full_facts(
        include_second_opportunity=True, validation_outcome="conditionally_validated"
    )
    opportunity_ids = list(facts.opportunities.keys())
    updated = dict(facts.opportunity_validations)
    del updated[opportunity_ids[1]]
    facts = replace(facts, opportunity_validations=updated)
    view = compute_validation_readiness(facts)
    assert view.level == "limited"
    assert view.missing_count == 1
    assert view.conditionally_validated_count == 1


@pytest.mark.parametrize(
    "status,expected_level",
    [
        ("draft", "limited"),
        ("calculated", "limited"),
        ("published", "ready"),
        ("superseded", "ready"),
        ("archived", "limited"),
    ],
)
def test_portfolio_readiness_level_by_status_parametrized(
    status: str, expected_level: str
) -> None:
    facts = make_full_facts(allocation_status=status)
    view = compute_portfolio_readiness(facts)
    assert view.level == expected_level


@pytest.mark.parametrize(
    "freshness,expected_level",
    [
        (0, "ready"),
        (1, "ready"),
        (59, "ready"),
        (60, "ready"),
        (61, "ready_with_warnings"),
        (120, "ready_with_warnings"),
        (10_000, "ready_with_warnings"),
    ],
)
def test_market_readiness_freshness_boundary_parametrized(
    freshness: int, expected_level: str
) -> None:
    evidence = OperatorEvidenceInput(market_data_freshness_minutes=freshness)
    facts = make_full_facts(evidence=evidence)
    view = compute_market_readiness(facts)
    assert view.level == expected_level


def test_market_readiness_stale_feed_but_no_regime_context_still_ready_with_warnings() -> (
    None
):
    evidence = OperatorEvidenceInput(market_data_freshness_minutes=120)
    facts = make_empty_facts(evidence=evidence)
    view = compute_market_readiness(facts)
    assert view.level == "ready_with_warnings"
    assert view.latest_regime_context is None


def test_research_readiness_exactly_at_stale_boundary_is_not_stale() -> None:
    facts = make_full_facts()
    boundary = NOW + timedelta(days=30)
    view = compute_research_readiness(facts, as_of=boundary)
    assert view.level == "ready"


def test_research_readiness_just_past_stale_boundary_is_not_ready() -> None:
    facts = make_full_facts()
    just_past = NOW + timedelta(days=30, seconds=1)
    view = compute_research_readiness(facts, as_of=just_past)
    assert view.level == "not_ready"


def test_research_readiness_partial_ranking_with_two_opportunities_is_limited() -> None:
    facts = make_full_facts(include_second_opportunity=True, include_ranking=True)
    opportunity_ids = list(facts.opportunities.keys())
    partial = dict(facts.opportunity_rankings)
    del partial[opportunity_ids[1]]
    facts = replace(facts, opportunity_rankings=partial)
    view = compute_research_readiness(facts, as_of=NOW)
    assert view.level == "limited"
    assert view.ranked_opportunity_count == 1
    assert view.opportunity_count == 2


def test_research_readiness_edge_count_zero_when_edges_stripped() -> None:
    facts = make_full_facts()
    stripped = replace(facts, edges={})
    view = compute_research_readiness(stripped, as_of=NOW)
    assert view.edge_count == 0
    assert view.opportunity_count == 1


def test_research_readiness_latest_activity_uses_latest_edge_when_newer() -> None:
    facts = make_full_facts()
    edge_id = next(iter(facts.edges))
    older_edge = replace(facts.edges[edge_id], created_at=NOW - timedelta(days=10))
    opportunity_id = next(iter(facts.opportunities))
    newer_opportunity = replace(facts.opportunities[opportunity_id], created_at=NOW)
    facts = replace(
        facts,
        edges={edge_id: older_edge},
        opportunities={opportunity_id: newer_opportunity},
    )
    view = compute_research_readiness(facts, as_of=NOW)
    assert view.latest_activity_at == NOW


@pytest.mark.parametrize(
    "kwargs,expected_level,reason_fragment",
    [
        ({"risk_outcome": "approved_with_warnings"}, "ready_with_warnings", "risk"),
        ({"risk_outcome": "rejected"}, "not_ready", "risk"),
        (
            {"validation_outcome": "conditionally_validated"},
            "ready_with_warnings",
            "validation",
        ),
        ({"validation_outcome": "rejected"}, "limited", "validation"),
        ({"allocation_status": "draft"}, "limited", "portfolio"),
        ({"allocation_status": "calculated"}, "limited", "portfolio"),
        ({"decision_status": "approved"}, "limited", "no published decision"),
        ({"decision_status": "draft"}, "limited", "no published decision"),
    ],
)
def test_operator_readiness_single_dimension_degradation(
    kwargs: dict[str, str], expected_level: str, reason_fragment: str
) -> None:
    facts = make_full_facts(**kwargs)  # type: ignore[arg-type]
    assessment = compute_operator_readiness(facts, as_of=NOW)
    assert assessment.level == expected_level
    assert reason_fragment in assessment.reasoning


def test_operator_readiness_two_dimensions_both_named_in_reasoning() -> None:
    facts = make_full_facts(risk_outcome="rejected", validation_outcome="rejected")
    assessment = compute_operator_readiness(facts, as_of=NOW)
    assert assessment.level == "not_ready"
    assert "risk" in assessment.reasoning
    assert "validation" in assessment.reasoning


def test_operator_readiness_worst_of_ready_with_warnings_and_limited_is_limited() -> (
    None
):
    facts = make_full_facts(
        risk_outcome="approved_with_warnings", validation_outcome="rejected"
    )
    assessment = compute_operator_readiness(facts, as_of=NOW)
    assert assessment.level == "limited"


def test_operator_readiness_decision_outcome_rejected_does_not_affect_level_when_published() -> (
    None
):
    facts = make_full_facts(decision_outcome="rejected", decision_status="published")
    assessment = compute_operator_readiness(facts, as_of=NOW)
    assert assessment.level == "ready"
    assert assessment.decision_published is True


def test_operator_readiness_reasoning_ends_with_period() -> None:
    assessment = compute_operator_readiness(make_full_facts(), as_of=NOW)
    assert assessment.reasoning.endswith(".")


def test_operator_readiness_reasoning_starts_with_overall_prefix() -> None:
    assessment = compute_operator_readiness(make_empty_facts(), as_of=NOW)
    assert assessment.reasoning.startswith("Overall readiness is not_ready:")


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
def test_operator_readiness_decision_published_by_status(
    decision_status: str, expected_published: bool
) -> None:
    facts = make_full_facts(decision_status=decision_status)
    assessment = compute_operator_readiness(facts, as_of=NOW)
    assert assessment.decision_published is expected_published


# --- full cross-product: "worst dimension wins, never averaged" -----------------------------


_RISK_LEVEL_BY_OUTCOME = {
    "approved": "ready",
    "approved_with_warnings": "ready_with_warnings",
    "rejected": "not_ready",
}
_VALIDATION_LEVEL_BY_OUTCOME = {
    "validated": "ready",
    "conditionally_validated": "ready_with_warnings",
    "rejected": "limited",
}
_PORTFOLIO_LEVEL_BY_STATUS = {"draft": "limited", "published": "ready"}
_READINESS_ORDER = {"ready": 0, "ready_with_warnings": 1, "limited": 2, "not_ready": 3}


@pytest.mark.parametrize(
    "risk_outcome,validation_outcome,allocation_status,decision_status",
    list(
        itertools.product(
            _RISK_LEVEL_BY_OUTCOME.keys(),
            _VALIDATION_LEVEL_BY_OUTCOME.keys(),
            _PORTFOLIO_LEVEL_BY_STATUS.keys(),
            ("approved", "published"),
        )
    ),
)
def test_operator_readiness_full_cross_product_worst_dimension_wins(
    risk_outcome: str,
    validation_outcome: str,
    allocation_status: str,
    decision_status: str,
) -> None:
    """Independently re-derives the expected overall level from each
    dimension's own known mapping, then asserts the engine's actual
    output matches -- exercising all 36 points of the (risk x validation
    x portfolio x decision-publication) space in one pass."""
    facts = make_full_facts(
        risk_outcome=risk_outcome,
        validation_outcome=validation_outcome,
        allocation_status=allocation_status,
        decision_status=decision_status,
    )
    assessment = compute_operator_readiness(facts, as_of=NOW)
    levels = [
        _RISK_LEVEL_BY_OUTCOME[risk_outcome],
        _VALIDATION_LEVEL_BY_OUTCOME[validation_outcome],
        _PORTFOLIO_LEVEL_BY_STATUS[allocation_status],
    ]
    if decision_status != "published":
        levels.append("limited")
    expected = max(levels, key=lambda lvl: _READINESS_ORDER[lvl])
    assert assessment.level == expected


@pytest.mark.parametrize(
    "freshness,as_of_offset_days,expected_market_level,expected_research_level",
    [
        (None, 0, "ready", "ready"),
        (30, 0, "ready", "ready"),
        (90, 0, "ready_with_warnings", "ready"),
        (None, 31, "ready", "not_ready"),
        (90, 31, "ready_with_warnings", "not_ready"),
    ],
)
def test_operator_readiness_market_and_research_combination(
    freshness: int | None,
    as_of_offset_days: int,
    expected_market_level: str,
    expected_research_level: str,
) -> None:
    evidence = OperatorEvidenceInput(market_data_freshness_minutes=freshness)
    facts = make_full_facts(evidence=evidence)
    as_of = NOW + timedelta(days=as_of_offset_days)
    assessment = compute_operator_readiness(facts, as_of=as_of)
    assert assessment.market.level == expected_market_level
    assert assessment.research.level == expected_research_level
