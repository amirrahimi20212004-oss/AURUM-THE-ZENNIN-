"""`portfolio.risk_governance.repository` tests. Requires a real
Postgres with migrations applied. `rank_opportunities()` is called
exactly once for this whole file (`[[aurum-test-isolation-pattern]]`).
Mirrors `test_portfolio_capital_allocation_repository.py`.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio.capital_allocation import register_allocation_set
from aurum_core.portfolio.risk_governance import repository
from aurum_core.portfolio.risk_governance.generation import register_risk_review
from aurum_core.portfolio.risk_governance.scoring import RiskGovernanceParameters
from aurum_core.research.edge_lifecycle import record_health_evaluation, register_edge
from aurum_core.research.opportunity_ranking import (
    evaluate_opportunity,
    rank_opportunities,
    register_opportunity,
)

_NOW = datetime.now(UTC)
D = Decimal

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
"""Guarantees a deterministic `"approved"` outcome with zero violations
regardless of the shared, persistent test database's own accumulated,
rank-dependent real facts (`[[aurum-test-isolation-pattern]]`) -- the
default `RiskGovernanceParameters()` alone is *not* safe for this, since
its own default 0.60 exposure ceiling sits right at the boundary
`capital_allocation`'s own internal cap structurally produces."""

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
maximally lenient, isolating the one structurally-robust breach
(`[[aurum-test-isolation-pattern]]`) -- mirrors
`test_portfolio_risk_governance_generation.py`'s identical fixture."""


def _id(prefix: str = "repo-test") -> str:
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


_POOL_APPROVED_IDS = tuple(_new_opportunity(i) for i in range(4))
_POOL_WARNINGS_IDS = tuple(_new_opportunity(i) for i in range(8))
_SINGLE_ID = _new_opportunity(0)

rank_opportunities(at=_NOW)

_CYCLE_APPROVED = register_allocation_set(at=_NOW, opportunity_ids=_POOL_APPROVED_IDS)
_ALLOCATION_SET_APPROVED_ID = _CYCLE_APPROVED.allocation_set.allocation_set_id

_CYCLE_WARNINGS = register_allocation_set(
    at=_NOW, opportunity_ids=_POOL_WARNINGS_IDS, cash_reserve_weight=D("0.30")
)
_ALLOCATION_SET_WARNINGS_ID = _CYCLE_WARNINGS.allocation_set.allocation_set_id

_CYCLE_REJECTED = register_allocation_set(
    at=_NOW, opportunity_ids=(_SINGLE_ID,), cash_reserve_weight=D("0.20")
)
_ALLOCATION_SET_REJECTED_ID = _CYCLE_REJECTED.allocation_set.allocation_set_id

_REVIEW_APPROVED = register_risk_review(
    allocation_set_id=_ALLOCATION_SET_APPROVED_ID, at=_NOW, parameters=_LENIENT
)
_REVIEW_WARNINGS = register_risk_review(
    allocation_set_id=_ALLOCATION_SET_WARNINGS_ID, at=_NOW, parameters=_STRICT_EXPOSURE
)
_REVIEW_REJECTED = register_risk_review(
    allocation_set_id=_ALLOCATION_SET_REJECTED_ID, at=_NOW
)


# --- insert_risk_review / get_risk_review_row / assemble_risk_review ------


def test_insert_risk_review_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="risk_review_id"):
        repository.insert_risk_review(
            risk_review_id="   ",
            allocation_set_id="set-1",
            version=1,
            parameters_version="v1",
            overall_governance_score=D("0.8"),
            assessments={},
            created_at=_NOW,
        )


def test_insert_risk_review_rejects_version_below_one() -> None:
    with pytest.raises(ValueError, match="version"):
        repository.insert_risk_review(
            risk_review_id=_id(),
            allocation_set_id="set-1",
            version=0,
            parameters_version="v1",
            overall_governance_score=D("0.8"),
            assessments={},
            created_at=_NOW,
        )


def test_insert_risk_review_rejects_out_of_range_score() -> None:
    with pytest.raises(ValueError, match="overall_governance_score"):
        repository.insert_risk_review(
            risk_review_id=_id(),
            allocation_set_id="set-1",
            version=1,
            parameters_version="v1",
            overall_governance_score=D("1.5"),
            assessments={},
            created_at=_NOW,
        )


def test_insert_risk_review_duplicate_raises() -> None:
    fixed_id = _id("dup-review")
    repository.insert_risk_review(
        risk_review_id=fixed_id,
        allocation_set_id="set-1",
        version=1,
        parameters_version="v1",
        overall_governance_score=D("0.8"),
        assessments={},
        created_at=_NOW,
    )
    with pytest.raises(repository.DuplicateRiskReviewError):
        repository.insert_risk_review(
            risk_review_id=fixed_id,
            allocation_set_id="set-1",
            version=1,
            parameters_version="v1",
            overall_governance_score=D("0.8"),
            assessments={},
            created_at=_NOW,
        )


def test_get_risk_review_row_returns_none_for_unknown_id() -> None:
    assert repository.get_risk_review_row(f"nonexistent-{uuid4().hex[:12]}") is None


def test_assemble_risk_review_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        repository.assemble_risk_review(f"nonexistent-{uuid4().hex[:12]}")


def test_assemble_risk_review_status_defaults_to_draft() -> None:
    fixed_id = _id("draft-review")
    repository.insert_risk_review(
        risk_review_id=fixed_id,
        allocation_set_id="set-1",
        version=1,
        parameters_version="v1",
        overall_governance_score=D("0.8"),
        assessments={"capital_preservation": D("0.7")},
        created_at=_NOW,
    )
    review = repository.assemble_risk_review(fixed_id)
    assert review.status == "draft"
    assert review.assessments == {"capital_preservation": D("0.7")}


# --- insert_risk_constraint / get_risk_constraint_row / assemble ------


def test_insert_risk_constraint_rejects_blank_constraint_type() -> None:
    with pytest.raises(ValueError, match="constraint_type"):
        repository.insert_risk_constraint(
            risk_constraint_id=_id(),
            risk_review_id="review-1",
            constraint_type="  ",
            target_reference="portfolio",
            limit_value=D("0.4"),
            observed_value=D("0.3"),
            breached=False,
            created_at=_NOW,
        )


def test_insert_risk_constraint_duplicate_raises() -> None:
    fixed_id = _id("dup-constraint")
    repository.insert_risk_constraint(
        risk_constraint_id=fixed_id,
        risk_review_id="review-1",
        constraint_type="max_position_size",
        target_reference="portfolio",
        limit_value=D("0.4"),
        observed_value=D("0.3"),
        breached=False,
        created_at=_NOW,
    )
    with pytest.raises(repository.DuplicateRiskConstraintError):
        repository.insert_risk_constraint(
            risk_constraint_id=fixed_id,
            risk_review_id="review-1",
            constraint_type="max_position_size",
            target_reference="portfolio",
            limit_value=D("0.4"),
            observed_value=D("0.3"),
            breached=False,
            created_at=_NOW,
        )


def test_get_risk_constraint_row_returns_none_for_unknown_id() -> None:
    assert repository.get_risk_constraint_row(f"nonexistent-{uuid4().hex[:12]}") is None


def test_assemble_risk_constraint_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        repository.assemble_risk_constraint(f"nonexistent-{uuid4().hex[:12]}")


# --- insert_risk_violation / get_risk_violation_row / assemble ------


def test_insert_risk_violation_rejects_blank_severity() -> None:
    with pytest.raises(ValueError, match="severity"):
        repository.insert_risk_violation(
            risk_violation_id=_id(),
            risk_review_id="review-1",
            constraint_type="max_position_size",
            observed_value=D("0.5"),
            threshold=D("0.4"),
            severity="  ",
            recommendation="Reduce it.",
            created_at=_NOW,
        )


def test_insert_risk_violation_duplicate_raises() -> None:
    fixed_id = _id("dup-violation")
    repository.insert_risk_violation(
        risk_violation_id=fixed_id,
        risk_review_id="review-1",
        constraint_type="max_position_size",
        observed_value=D("0.5"),
        threshold=D("0.4"),
        severity="medium",
        recommendation="Reduce it.",
        created_at=_NOW,
    )
    with pytest.raises(repository.DuplicateRiskViolationError):
        repository.insert_risk_violation(
            risk_violation_id=fixed_id,
            risk_review_id="review-1",
            constraint_type="max_position_size",
            observed_value=D("0.5"),
            threshold=D("0.4"),
            severity="medium",
            recommendation="Reduce it.",
            created_at=_NOW,
        )


def test_get_risk_violation_row_returns_none_for_unknown_id() -> None:
    assert repository.get_risk_violation_row(f"nonexistent-{uuid4().hex[:12]}") is None


def test_assemble_risk_violation_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        repository.assemble_risk_violation(f"nonexistent-{uuid4().hex[:12]}")


# --- insert_risk_decision / get_risk_decision_row / assemble ------


def test_insert_risk_decision_rejects_blank_outcome() -> None:
    with pytest.raises(ValueError, match="outcome"):
        repository.insert_risk_decision(
            risk_decision_id=_id(),
            risk_review_id="review-1",
            outcome="  ",
            reasoning="Approved.",
            created_at=_NOW,
        )


def test_insert_risk_decision_duplicate_raises() -> None:
    """`risk_decisions.risk_review_id` is itself unique (docs/67 §4) --
    `review_id` must be freshly generated per run, unlike a plain
    non-unique foreign-key-style column
    (`[[aurum-test-isolation-pattern]]`)."""
    fixed_id = _id("dup-decision")
    review_id = _id("dup-decision-review")
    repository.insert_risk_decision(
        risk_decision_id=fixed_id,
        risk_review_id=review_id,
        outcome="approved",
        reasoning="Approved.",
        created_at=_NOW,
    )
    with pytest.raises(repository.DuplicateRiskDecisionError):
        repository.insert_risk_decision(
            risk_decision_id=fixed_id,
            risk_review_id=review_id,
            outcome="approved",
            reasoning="Approved.",
            created_at=_NOW,
        )


def test_get_risk_decision_row_returns_none_for_unknown_id() -> None:
    assert repository.get_risk_decision_row(f"nonexistent-{uuid4().hex[:12]}") is None


def test_assemble_risk_decision_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        repository.assemble_risk_decision(f"nonexistent-{uuid4().hex[:12]}")


# --- insert_risk_review_history ------


def test_insert_risk_review_history_duplicate_raises() -> None:
    fixed_id = _id("dup-history")
    repository.insert_risk_review_history(
        risk_review_history_id=fixed_id,
        allocation_set_id="set-1",
        previous_risk_review_id="review-1",
        new_risk_review_id="review-2",
        previous_governance_score=D("0.6"),
        new_governance_score=D("0.8"),
        previous_outcome="approved_with_warnings",
        new_outcome="approved",
        new_version=2,
        recorded_at=_NOW,
    )
    with pytest.raises(repository.DuplicateRiskReviewHistoryError):
        repository.insert_risk_review_history(
            risk_review_history_id=fixed_id,
            allocation_set_id="set-1",
            previous_risk_review_id="review-1",
            new_risk_review_id="review-2",
            previous_governance_score=D("0.6"),
            new_governance_score=D("0.8"),
            previous_outcome="approved_with_warnings",
            new_outcome="approved",
            new_version=2,
            recorded_at=_NOW,
        )


def test_get_risk_review_history_row_returns_none_for_unknown_id() -> None:
    assert (
        repository.get_risk_review_history_row(f"nonexistent-{uuid4().hex[:12]}")
        is None
    )


def test_assemble_risk_review_history_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        repository.assemble_risk_review_history(f"nonexistent-{uuid4().hex[:12]}")


# --- higher-level retrieval, using the module fixture reviews ------


def test_list_all_risk_reviews_includes_freshly_registered_one() -> None:
    all_ids = {r.risk_review_id for r in repository.list_all_risk_reviews()}
    assert _REVIEW_APPROVED.risk_review.risk_review_id in all_ids


def test_list_risk_reviews_by_status_approved_includes_the_approved_review() -> None:
    approved_ids = {
        r.risk_review_id for r in repository.list_risk_reviews_by_status("approved")
    }
    assert _REVIEW_APPROVED.risk_review.risk_review_id in approved_ids


def test_list_risk_reviews_for_allocation_set_returns_every_version() -> None:
    second = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_APPROVED_ID, at=_NOW
    )
    versions = [
        r.version
        for r in repository.list_risk_reviews_for_allocation_set(
            _ALLOCATION_SET_APPROVED_ID
        )
    ]
    assert _REVIEW_APPROVED.risk_review.version in versions
    assert second.risk_review.version in versions


def test_get_latest_risk_review_returns_the_most_recently_created() -> None:
    """A far-future timestamp, not merely a fresh `datetime.now(UTC)` --
    `risk_reviews` is written to by several sibling test files
    (`migration.py`'s/`schema_grants.py`'s own raw-SQL fixtures, each
    stamped with their own real `datetime.now(UTC)`), and this test's
    own position in a full-suite run relative to theirs is not
    guaranteed (execution order can legitimately place an expensive
    fixture-heavy file, such as `monitoring.py`'s own
    `rank_opportunities()`-driven setup, between this test and a
    sibling file's insert, consuming any merely-small buffer). A multi-
    year offset is order-independent: no other test in this suite ever
    backdates or postdates a fixture that far
    (`[[aurum-test-isolation-pattern]]`)."""
    later = datetime.now(UTC) + timedelta(days=3650)
    fresh = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_APPROVED_ID, at=later
    )
    latest = repository.get_latest_risk_review()
    assert latest is not None
    assert latest.risk_review_id == fresh.risk_review.risk_review_id


def test_get_latest_risk_review_for_allocation_set_returns_highest_version() -> None:
    fresh = register_risk_review(allocation_set_id=_ALLOCATION_SET_APPROVED_ID, at=_NOW)
    latest = repository.get_latest_risk_review_for_allocation_set(
        _ALLOCATION_SET_APPROVED_ID
    )
    assert latest is not None
    assert latest.risk_review_id == fresh.risk_review.risk_review_id


def test_get_latest_risk_review_for_allocation_set_none_for_unknown_set() -> None:
    assert (
        repository.get_latest_risk_review_for_allocation_set(
            f"nonexistent-{uuid4().hex[:12]}"
        )
        is None
    )


def test_get_current_risk_review_for_allocation_set_is_the_supersedable_one() -> None:
    current = repository.get_current_risk_review_for_allocation_set(
        _ALLOCATION_SET_APPROVED_ID
    )
    assert current is not None
    assert current.status in ("draft", "evaluated", "approved")


def test_get_current_risk_review_for_allocation_set_excludes_given_id() -> None:
    current = repository.get_current_risk_review_for_allocation_set(
        _ALLOCATION_SET_APPROVED_ID
    )
    assert current is not None
    excluded = repository.get_current_risk_review_for_allocation_set(
        _ALLOCATION_SET_APPROVED_ID, exclude_risk_review_id=current.risk_review_id
    )
    assert excluded is None or excluded.risk_review_id != current.risk_review_id


def test_get_current_risk_review_for_allocation_set_none_when_only_rejected() -> None:
    assert (
        repository.get_current_risk_review_for_allocation_set(
            _ALLOCATION_SET_REJECTED_ID
        )
        is None
    )


def test_get_risk_review_by_version_finds_the_right_one() -> None:
    review = repository.get_risk_review_by_version(_ALLOCATION_SET_APPROVED_ID, 1)
    assert review is not None
    assert review.version == 1


def test_get_risk_review_by_version_returns_none_for_never_used_version() -> None:
    assert (
        repository.get_risk_review_by_version(_ALLOCATION_SET_APPROVED_ID, 999) is None
    )


def test_list_constraints_for_review_matches_generation_result() -> None:
    constraints = repository.list_constraints_for_review(
        _REVIEW_APPROVED.risk_review.risk_review_id
    )
    assert len(constraints) == len(_REVIEW_APPROVED.constraints)


def test_list_risk_reviews_by_constraint_type_includes_the_review() -> None:
    reviews = repository.list_risk_reviews_by_constraint_type("capital_preservation")
    review_ids = {r.risk_review_id for r in reviews}
    assert _REVIEW_APPROVED.risk_review.risk_review_id in review_ids


def test_list_violations_for_review_matches_generation_result() -> None:
    violations = repository.list_violations_for_review(
        _REVIEW_WARNINGS.risk_review.risk_review_id
    )
    assert len(violations) == len(_REVIEW_WARNINGS.violations)
    assert {v.constraint_type for v in violations} == {
        "max_sector_exposure",
        "max_asset_exposure",
        "max_strategy_exposure",
    }


def test_list_violations_for_review_empty_for_clean_review() -> None:
    violations = repository.list_violations_for_review(
        _REVIEW_APPROVED.risk_review.risk_review_id
    )
    assert violations == ()


def test_get_decision_for_review_matches_generation_result() -> None:
    decision = repository.get_decision_for_review(
        _REVIEW_APPROVED.risk_review.risk_review_id
    )
    assert decision is not None
    assert decision.outcome == "approved"


def test_get_decision_for_review_none_when_never_decided() -> None:
    fixed_id = _id("undecided-review")
    repository.insert_risk_review(
        risk_review_id=fixed_id,
        allocation_set_id="set-1",
        version=1,
        parameters_version="v1",
        overall_governance_score=D("0.8"),
        assessments={},
        created_at=_NOW,
    )
    assert repository.get_decision_for_review(fixed_id) is None


def test_list_risk_reviews_by_outcome_approved() -> None:
    reviews = repository.list_risk_reviews_by_outcome("approved")
    review_ids = {r.risk_review_id for r in reviews}
    assert _REVIEW_APPROVED.risk_review.risk_review_id in review_ids


def test_list_approved_risk_reviews_includes_both_outcomes() -> None:
    approved = repository.list_approved_risk_reviews()
    approved_ids = {r.risk_review_id for r in approved}
    assert _REVIEW_APPROVED.risk_review.risk_review_id in approved_ids
    assert _REVIEW_WARNINGS.risk_review.risk_review_id in approved_ids
    assert _REVIEW_REJECTED.risk_review.risk_review_id not in approved_ids


def test_list_rejected_risk_reviews_only_rejected() -> None:
    rejected = repository.list_rejected_risk_reviews()
    rejected_ids = {r.risk_review_id for r in rejected}
    assert _REVIEW_REJECTED.risk_review.risk_review_id in rejected_ids
    assert _REVIEW_APPROVED.risk_review.risk_review_id not in rejected_ids
    assert _REVIEW_WARNINGS.risk_review.risk_review_id not in rejected_ids


def test_list_risk_review_history_for_allocation_set_grows_across_registrations() -> (
    None
):
    before = len(
        repository.list_risk_review_history_for_allocation_set(
            _ALLOCATION_SET_APPROVED_ID
        )
    )
    register_risk_review(allocation_set_id=_ALLOCATION_SET_APPROVED_ID, at=_NOW)
    after = len(
        repository.list_risk_review_history_for_allocation_set(
            _ALLOCATION_SET_APPROVED_ID
        )
    )
    assert after == before + 1


def test_list_risk_review_history_for_allocation_set_empty_for_never_reregistered() -> (
    None
):
    assert (
        repository.list_risk_review_history_for_allocation_set(
            _ALLOCATION_SET_REJECTED_ID
        )
        == ()
    )
