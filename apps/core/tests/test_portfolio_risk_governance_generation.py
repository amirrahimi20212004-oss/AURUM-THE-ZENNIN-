"""`portfolio.risk_governance.generation.register_risk_review` tests.
Requires a real Postgres with migrations applied. `rank_opportunities()`
is called exactly once for this whole file
(`[[aurum-test-isolation-pattern]]`) -- three module-level allocation
sets (a fully-lenient-parameters pool, a default-parameters pool
engineered to breach sector/asset/strategy exposure, and a single,
deliberately over-concentrated opportunity) are built from one ranking
pass and reused across every test via their own already-registered
`allocation_set_id`s.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio.capital_allocation import register_allocation_set
from aurum_core.portfolio.risk_governance import repository
from aurum_core.portfolio.risk_governance.events import list_events_for_risk_review
from aurum_core.portfolio.risk_governance.generation import register_risk_review
from aurum_core.portfolio.risk_governance.scoring import (
    KNOWN_RISK_ASSESSMENT_DIMENSIONS,
    RiskGovernanceParameters,
)
from aurum_core.research.edge_lifecycle import record_health_evaluation, register_edge
from aurum_core.research.opportunity_ranking import (
    evaluate_opportunity,
    rank_opportunities,
    register_opportunity,
)

_NOW = datetime.now(UTC)
D = Decimal

_STRICT_EXPOSURE = RiskGovernanceParameters(
    capital_preservation_ceiling=D("1"),
    max_portfolio_drawdown_ceiling=D("1"),
    max_position_size_ceiling=D("1"),
    max_sector_exposure_ceiling=D("0.50"),
    max_asset_exposure_ceiling=D("0.50"),
    max_strategy_exposure_ceiling=D("0.50"),
    max_correlated_exposure_ceiling=D("1"),
    max_portfolio_volatility_ceiling=D("1"),
    max_leverage_ceiling=D("1"),
    cash_reserve_requirement_floor=D("0"),
    liquidity_requirement_floor=D("0"),
    risk_budget_ceiling=D("1"),
    concentration_threshold_ceiling=D("1"),
    approval_score_floor=D("0"),
    rejection_score_floor=D("0"),
)
"""Every dimension except sector/asset/strategy exposure is pinned
maximally lenient -- those three are deliberately below
`capital_allocation`'s own internal 0.60 exposure cap (ADR-0050), which
structurally pushes the shared "unclassified" bucket right up against
that ceiling regardless of which real, rank-dependent weights the
shared, persistent test database's own accumulated opportunity pool
happens to produce (`[[aurum-test-isolation-pattern]]`) -- a real,
independent second opinion using a stricter policy than Allocation's
own, never a fabricated one, isolated from every other dimension's own
real-valued (and therefore run-to-run varying) drift."""

_LENIENT = RiskGovernanceParameters(
    capital_preservation_ceiling=D("1"),
    max_portfolio_drawdown_ceiling=D("1"),
    max_position_size_ceiling=D("1"),
    max_sector_exposure_ceiling=D("1"),
    max_asset_exposure_ceiling=D("1"),
    max_strategy_exposure_ceiling=D("1"),
    max_correlated_exposure_ceiling=D("1"),
    max_portfolio_volatility_ceiling=D("1"),
    max_leverage_ceiling=D("1"),
    cash_reserve_requirement_floor=D("0"),
    liquidity_requirement_floor=D("0"),
    risk_budget_ceiling=D("1"),
    concentration_threshold_ceiling=D("1"),
    approval_score_floor=D("0"),
    rejection_score_floor=D("0"),
)


def _id(prefix: str = "gen-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_opportunity(i: int) -> str:
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.5") + D(str(i % 7)) * D("0.05"),
        stability=D("0.5"),
        regime_consistency=D("0.6"),
        at=_NOW,
    )
    opportunity_id = _id("opp")
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    return opportunity_id


_POOL_LENIENT_IDS = tuple(_new_opportunity(i) for i in range(4))
_POOL_WARNINGS_IDS = tuple(_new_opportunity(i) for i in range(8))
_SINGLE_OPPORTUNITY_ID = _new_opportunity(0)

rank_opportunities(at=_NOW)

_CYCLE_LENIENT = register_allocation_set(at=_NOW, opportunity_ids=_POOL_LENIENT_IDS)
_ALLOCATION_SET_LENIENT_ID = _CYCLE_LENIENT.allocation_set.allocation_set_id

_CYCLE_WARNINGS = register_allocation_set(
    at=_NOW, opportunity_ids=_POOL_WARNINGS_IDS, cash_reserve_weight=D("0.30")
)
_ALLOCATION_SET_WARNINGS_ID = _CYCLE_WARNINGS.allocation_set.allocation_set_id

_CYCLE_REJECTED = register_allocation_set(
    at=_NOW, opportunity_ids=(_SINGLE_OPPORTUNITY_ID,), cash_reserve_weight=D("0.20")
)
_ALLOCATION_SET_REJECTED_ID = _CYCLE_REJECTED.allocation_set.allocation_set_id


# --- basic validation -------------------------------------------------


def test_register_risk_review_raises_lookup_error_for_unknown_allocation_set() -> None:
    with pytest.raises(LookupError):
        register_risk_review(
            allocation_set_id=f"nonexistent-{uuid4().hex[:12]}", at=_NOW
        )


# --- fully-lenient pool: guaranteed approved -------------------------------------------------


def test_lenient_pool_is_approved_with_no_violations() -> None:
    result = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_LENIENT_ID, at=_NOW, parameters=_LENIENT
    )
    assert result.decision.outcome == "approved"
    assert result.violations == ()
    assert result.risk_review.status == "approved"


def test_lenient_pool_produces_thirteen_constraint_checks() -> None:
    """One check per always-present dimension (9) plus one per non-empty
    exposure bucket (sector/asset/strategy/correlated -- each opportunity
    defaults to a single "unclassified" bucket, so exactly 4 more)."""
    result = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_LENIENT_ID, at=_NOW, parameters=_LENIENT
    )
    assert len(result.constraints) == 13
    assert {c.constraint_type for c in result.constraints} == {
        "capital_preservation",
        "max_portfolio_drawdown",
        "max_position_size",
        "max_sector_exposure",
        "max_asset_exposure",
        "max_strategy_exposure",
        "max_correlated_exposure",
        "max_portfolio_volatility",
        "max_leverage",
        "cash_reserve_requirement",
        "liquidity_requirement",
        "risk_budget",
        "concentration_threshold",
    }


def test_lenient_pool_assessments_cover_all_nine_dimensions() -> None:
    result = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_LENIENT_ID, at=_NOW, parameters=_LENIENT
    )
    assert set(result.risk_review.assessments) == KNOWN_RISK_ASSESSMENT_DIMENSIONS


def test_lenient_pool_overall_governance_score_is_in_unit_range() -> None:
    result = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_LENIENT_ID, at=_NOW, parameters=_LENIENT
    )
    assert D("0") <= result.risk_review.overall_governance_score <= D("1")


def test_lenient_pool_fires_the_approved_event_sequence() -> None:
    result = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_LENIENT_ID, at=_NOW, parameters=_LENIENT
    )
    kinds = [
        e.kind for e in list_events_for_risk_review(result.risk_review.risk_review_id)
    ]
    assert kinds[0] == "RiskReviewCreated"
    assert kinds[1] == "RiskReviewCompleted"
    assert kinds.count("ConstraintEvaluated") == 13
    assert kinds[-1] == "RiskApproved"
    assert "RiskViolationRecorded" not in kinds


# --- default-parameters pool: guaranteed approved_with_warnings ---------------


def test_warnings_pool_breaches_exposure_but_is_not_rejected() -> None:
    result = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_WARNINGS_ID,
        at=_NOW,
        parameters=_STRICT_EXPOSURE,
    )
    assert result.decision.outcome == "approved_with_warnings"
    assert len(result.violations) == 3
    assert all(v.severity != "critical" for v in result.violations)


def test_warnings_pool_violations_are_exposure_breaches() -> None:
    result = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_WARNINGS_ID,
        at=_NOW,
        parameters=_STRICT_EXPOSURE,
    )
    violated_types = {v.constraint_type for v in result.violations}
    assert violated_types == {
        "max_sector_exposure",
        "max_asset_exposure",
        "max_strategy_exposure",
    }
    assert all(v.severity == "medium" for v in result.violations)


def test_warnings_pool_fires_violation_recorded_events() -> None:
    result = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_WARNINGS_ID,
        at=_NOW,
        parameters=_STRICT_EXPOSURE,
    )
    events = list_events_for_risk_review(result.risk_review.risk_review_id)
    kinds = [e.kind for e in events]
    assert kinds.count("RiskViolationRecorded") == len(result.violations)
    assert kinds[-1] == "RiskApprovedWithWarnings"


# --- single, over-concentrated opportunity: guaranteed rejected ---------------


def test_single_concentrated_opportunity_is_rejected() -> None:
    result = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_REJECTED_ID, at=_NOW
    )
    assert result.decision.outcome == "rejected"
    assert result.risk_review.status == "rejected"
    critical = [v for v in result.violations if v.severity == "critical"]
    assert len(critical) >= 1


def test_single_concentrated_opportunity_fires_rejected_event() -> None:
    result = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_REJECTED_ID, at=_NOW
    )
    kinds = [
        e.kind for e in list_events_for_risk_review(result.risk_review.risk_review_id)
    ]
    assert kinds[-1] == "RiskRejected"


def test_single_concentrated_opportunity_breaches_concentration_threshold() -> None:
    """A single allocated opportunity is, by construction, maximally
    concentrated (Herfindahl-style `concentration_index == 1`) -- this
    is what actually forces the critical breach here, not the largest-
    weight constraints, since `capital_allocation`'s own default
    `max_allocation_weight` cap (0.35) already keeps any single
    allocation under `risk_governance`'s own 0.40 capital-preservation
    ceiling (ADR-0050/ADR-0051 Context: two independent policies, each
    already lenient enough on its own that only their interaction
    surfaces this particular breach)."""
    result = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_REJECTED_ID, at=_NOW
    )
    by_type = {c.constraint_type: c for c in result.constraints}
    assert by_type["capital_preservation"].breached is False
    assert by_type["concentration_threshold"].breached is True
    assert by_type["concentration_threshold"].observed_value == D("1")
    critical = [
        v for v in result.violations if v.constraint_type == "concentration_threshold"
    ]
    assert len(critical) == 1
    assert critical[0].severity == "critical"


# --- version increment / supersession / history ------------------------


def test_second_registration_increments_version() -> None:
    first = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_LENIENT_ID, at=_NOW, parameters=_LENIENT
    )
    second = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_LENIENT_ID, at=_NOW, parameters=_LENIENT
    )
    assert second.risk_review.version == first.risk_review.version + 1


def test_second_registration_supersedes_the_approved_prior() -> None:
    first = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_LENIENT_ID, at=_NOW, parameters=_LENIENT
    )
    register_risk_review(
        allocation_set_id=_ALLOCATION_SET_LENIENT_ID, at=_NOW, parameters=_LENIENT
    )
    refreshed_first = repository.assemble_risk_review(first.risk_review.risk_review_id)
    assert refreshed_first.status == "superseded"


def test_second_registration_writes_a_history_row() -> None:
    first = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_LENIENT_ID, at=_NOW, parameters=_LENIENT
    )
    second = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_LENIENT_ID, at=_NOW, parameters=_LENIENT
    )
    history = repository.list_risk_review_history_for_allocation_set(
        _ALLOCATION_SET_LENIENT_ID
    )
    matching = [
        h for h in history if h.new_risk_review_id == second.risk_review.risk_review_id
    ]
    assert len(matching) == 1
    assert matching[0].previous_risk_review_id == first.risk_review.risk_review_id
    assert matching[0].new_version == second.risk_review.version


def test_rejected_prior_is_never_superseded() -> None:
    first = register_risk_review(allocation_set_id=_ALLOCATION_SET_REJECTED_ID, at=_NOW)
    assert first.decision.outcome == "rejected"
    second = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_REJECTED_ID, at=_NOW
    )
    refreshed_first = repository.assemble_risk_review(first.risk_review.risk_review_id)
    assert refreshed_first.status == "rejected"
    history = repository.list_risk_review_history_for_allocation_set(
        _ALLOCATION_SET_REJECTED_ID
    )
    matching = [
        h for h in history if h.new_risk_review_id == second.risk_review.risk_review_id
    ]
    assert matching == []


# --- explicit risk_review_id / duplicates ------------------------


def test_explicit_risk_review_id_is_honored() -> None:
    fixed_id = _id("fixed-review")
    result = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_LENIENT_ID,
        at=_NOW,
        parameters=_LENIENT,
        risk_review_id=fixed_id,
    )
    assert result.risk_review.risk_review_id == fixed_id


def test_duplicate_risk_review_id_raises() -> None:
    fixed_id = _id("dup-review")
    register_risk_review(
        allocation_set_id=_ALLOCATION_SET_LENIENT_ID,
        at=_NOW,
        parameters=_LENIENT,
        risk_review_id=fixed_id,
    )
    with pytest.raises(repository.DuplicateRiskReviewError):
        register_risk_review(
            allocation_set_id=_ALLOCATION_SET_LENIENT_ID,
            at=_NOW,
            parameters=_LENIENT,
            risk_review_id=fixed_id,
        )


# --- custom parameters shift the decision boundary ------------------------


def test_impossible_score_floor_forces_rejection() -> None:
    strict = RiskGovernanceParameters(
        capital_preservation_ceiling=D("1"),
        max_portfolio_drawdown_ceiling=D("1"),
        max_position_size_ceiling=D("1"),
        max_sector_exposure_ceiling=D("1"),
        max_asset_exposure_ceiling=D("1"),
        max_strategy_exposure_ceiling=D("1"),
        max_correlated_exposure_ceiling=D("1"),
        max_portfolio_volatility_ceiling=D("1"),
        max_leverage_ceiling=D("1"),
        cash_reserve_requirement_floor=D("0"),
        liquidity_requirement_floor=D("0"),
        risk_budget_ceiling=D("1"),
        concentration_threshold_ceiling=D("1"),
        approval_score_floor=D("1"),
        rejection_score_floor=D("1"),
    )
    result = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_LENIENT_ID, at=_NOW, parameters=strict
    )
    assert result.decision.outcome == "rejected"
    assert "below the rejection floor" in result.decision.reasoning
