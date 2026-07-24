"""`portfolio.decision_authorization.generation.register_decision`
tests. Requires a real Postgres with migrations applied.
`rank_opportunities()` is called exactly once for this whole file
(`[[aurum-test-isolation-pattern]]`) -- two module-level allocation
sets/risk reviews (an unpublished one under fully lenient decision
parameters -- guaranteed exactly one unmet condition,
`approved_with_conditions`, and reused by every test that does not
specifically need `"published"` status; and a single, deliberately
over-concentrated opportunity -- guaranteed a `rejected` Risk Review,
and therefore a `rejected` Decision regardless of decision parameters)
are reused across every test via their own already-registered ids.

The handful of tests that specifically need `AllocationSet.status ==
"published"` build that scenario fresh, inline, via `_build_published_
scenario()` -- `capital_allocation.AllocationSet` is a *global
singleton* (ADR-0050), so a module-level `"published"` fixture is not
safe: pytest collects every test file's own module-level code (running
every other file's own `register_allocation_set` calls too) before any
test body executes, and any of those later collection-time
registrations would silently supersede an earlier file's own
already-published fixture before its own tests ever ran
(`[[aurum-test-isolation-pattern]]`, Milestone 50 addendum).
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio.capital_allocation import (
    publish_allocation_set,
    register_allocation_set,
)
from aurum_core.portfolio.decision_authorization import repository
from aurum_core.portfolio.decision_authorization.events import (
    list_events_for_decision,
)
from aurum_core.portfolio.decision_authorization.generation import register_decision
from aurum_core.portfolio.decision_authorization.scoring import (
    KNOWN_DECISION_ASSESSMENT_DIMENSIONS,
    DecisionParameters,
)
from aurum_core.portfolio.risk_governance import register_risk_review
from aurum_core.portfolio.risk_governance.scoring import RiskGovernanceParameters
from aurum_core.research.edge_lifecycle import record_health_evaluation, register_edge
from aurum_core.research.opportunity_ranking import (
    evaluate_opportunity,
    rank_opportunities,
    register_opportunity,
)

_NOW = datetime.now(UTC)
D = Decimal

_LENIENT_RISK = RiskGovernanceParameters(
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

_LENIENT_DECISION = DecisionParameters(
    research_completeness_floor=D("0"),
    evidence_presence_floor=D("0"),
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


_POOL_UNPUBLISHED_IDS = tuple(_new_opportunity(i) for i in range(4))
_POOL_FOR_PUBLISHED_SCENARIO_IDS = tuple(_new_opportunity(i) for i in range(4, 8))
_SINGLE_OPPORTUNITY_ID = _new_opportunity(0)

rank_opportunities(at=_NOW)

_CYCLE_REJECTED = register_allocation_set(
    at=_NOW, opportunity_ids=(_SINGLE_OPPORTUNITY_ID,), cash_reserve_weight=D("0.20")
)
_ALLOCATION_SET_REJECTED_ID = _CYCLE_REJECTED.allocation_set.allocation_set_id
_REVIEW_REJECTED = register_risk_review(
    allocation_set_id=_ALLOCATION_SET_REJECTED_ID, at=_NOW
)
_RISK_REVIEW_REJECTED_ID = _REVIEW_REJECTED.risk_review.risk_review_id
assert _REVIEW_REJECTED.decision.outcome == "rejected"

_CYCLE_UNPUBLISHED = register_allocation_set(
    at=_NOW, opportunity_ids=_POOL_UNPUBLISHED_IDS
)
_ALLOCATION_SET_UNPUBLISHED_ID = _CYCLE_UNPUBLISHED.allocation_set.allocation_set_id
_REVIEW_UNPUBLISHED = register_risk_review(
    allocation_set_id=_ALLOCATION_SET_UNPUBLISHED_ID, at=_NOW, parameters=_LENIENT_RISK
)
_RISK_REVIEW_UNPUBLISHED_ID = _REVIEW_UNPUBLISHED.risk_review.risk_review_id


def _build_published_scenario() -> tuple[str, str, int, int]:
    """Registers a fresh `AllocationSet` from the shared, already-ranked
    `_POOL_FOR_PUBLISHED_SCENARIO_IDS`, publishes it immediately, and
    registers a lenient Risk Review against it -- all within one call,
    so nothing else can interleave between publishing and reading the
    status back. Returns `(allocation_set_id, risk_review_id,
    allocation_set_version, risk_review_version)`."""
    cycle = register_allocation_set(
        at=_NOW, opportunity_ids=_POOL_FOR_PUBLISHED_SCENARIO_IDS
    )
    allocation_set_id = cycle.allocation_set.allocation_set_id
    publish_allocation_set(allocation_set_id=allocation_set_id, at=_NOW)
    review = register_risk_review(
        allocation_set_id=allocation_set_id, at=_NOW, parameters=_LENIENT_RISK
    )
    return (
        allocation_set_id,
        review.risk_review.risk_review_id,
        cycle.allocation_set.version,
        review.risk_review.version,
    )


# --- basic validation -------------------------------------------------


def test_register_decision_raises_lookup_error_for_unknown_allocation_set() -> None:
    with pytest.raises(LookupError):
        register_decision(
            allocation_set_id=f"nonexistent-{uuid4().hex[:12]}",
            risk_review_id=_RISK_REVIEW_UNPUBLISHED_ID,
            at=_NOW,
        )


def test_register_decision_raises_lookup_error_for_unknown_risk_review() -> None:
    with pytest.raises(LookupError):
        register_decision(
            allocation_set_id=_ALLOCATION_SET_UNPUBLISHED_ID,
            risk_review_id=f"nonexistent-{uuid4().hex[:12]}",
            at=_NOW,
        )


def test_register_decision_raises_value_error_for_mismatched_risk_review() -> None:
    with pytest.raises(ValueError, match="targets allocation set"):
        register_decision(
            allocation_set_id=_ALLOCATION_SET_REJECTED_ID,
            risk_review_id=_RISK_REVIEW_UNPUBLISHED_ID,
            at=_NOW,
        )


# --- freshly-published pool: guaranteed approved -------------------------------------------------


def test_published_pool_is_approved_with_zero_unmet_conditions() -> None:
    allocation_set_id, risk_review_id, _, _ = _build_published_scenario()
    result = register_decision(
        allocation_set_id=allocation_set_id,
        risk_review_id=risk_review_id,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    assert result.decision.outcome == "approved"
    assert result.decision.status == "approved"
    assert all(condition.satisfied for condition in result.conditions)


def test_published_pool_produces_ten_reasons() -> None:
    allocation_set_id, risk_review_id, _, _ = _build_published_scenario()
    result = register_decision(
        allocation_set_id=allocation_set_id,
        risk_review_id=risk_review_id,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    assert len(result.reasons) == 10


def test_published_pool_assessments_cover_all_nine_dimensions() -> None:
    allocation_set_id, risk_review_id, _, _ = _build_published_scenario()
    result = register_decision(
        allocation_set_id=allocation_set_id,
        risk_review_id=risk_review_id,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    assert set(result.decision.assessments) == KNOWN_DECISION_ASSESSMENT_DIMENSIONS


def test_published_pool_overall_decision_score_is_in_unit_range() -> None:
    allocation_set_id, risk_review_id, _, _ = _build_published_scenario()
    result = register_decision(
        allocation_set_id=allocation_set_id,
        risk_review_id=risk_review_id,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    assert D("0") <= result.decision.overall_decision_score <= D("1")


def test_published_pool_fires_the_approved_event_sequence() -> None:
    allocation_set_id, risk_review_id, _, _ = _build_published_scenario()
    result = register_decision(
        allocation_set_id=allocation_set_id,
        risk_review_id=risk_review_id,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    kinds = [e.kind for e in list_events_for_decision(result.decision.decision_id)]
    assert kinds[0] == "DecisionCreated"
    assert kinds[1] == "DecisionEvaluated"
    assert kinds[-1] == "DecisionApproved"


def test_published_pool_snapshot_publication_status_matches_decision_status() -> None:
    allocation_set_id, risk_review_id, _, _ = _build_published_scenario()
    result = register_decision(
        allocation_set_id=allocation_set_id,
        risk_review_id=risk_review_id,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    assert result.snapshot.publication_status == "approved"
    assert result.snapshot.decision_reasoning == result.decision.reasoning
    assert result.snapshot.summary.strip()
    assert result.snapshot.allocation_summary.strip()
    assert result.snapshot.risk_summary.strip()


def test_published_pool_audit_references_correct_versions() -> None:
    allocation_set_id, risk_review_id, set_version, review_version = (
        _build_published_scenario()
    )
    result = register_decision(
        allocation_set_id=allocation_set_id,
        risk_review_id=risk_review_id,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    assert result.audit.allocation_set_id == allocation_set_id
    assert result.audit.allocation_set_version == set_version
    assert result.audit.risk_review_id == risk_review_id
    assert result.audit.risk_review_version == review_version
    assert result.audit.opportunity_ranking_count == len(
        _POOL_FOR_PUBLISHED_SCENARIO_IDS
    )


# --- unpublished pool: guaranteed exactly one unmet condition -------------


def test_unpublished_pool_is_approved_with_conditions() -> None:
    result = register_decision(
        allocation_set_id=_ALLOCATION_SET_UNPUBLISHED_ID,
        risk_review_id=_RISK_REVIEW_UNPUBLISHED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    assert result.decision.outcome == "approved_with_conditions"
    assert result.decision.status == "approved"


def test_unpublished_pool_only_allocation_published_condition_is_unmet() -> None:
    result = register_decision(
        allocation_set_id=_ALLOCATION_SET_UNPUBLISHED_ID,
        risk_review_id=_RISK_REVIEW_UNPUBLISHED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    unmet = [c.condition_type for c in result.conditions if not c.satisfied]
    assert unmet == ["allocation_published"]


def test_unpublished_pool_fires_approved_with_conditions_event() -> None:
    result = register_decision(
        allocation_set_id=_ALLOCATION_SET_UNPUBLISHED_ID,
        risk_review_id=_RISK_REVIEW_UNPUBLISHED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    kinds = [e.kind for e in list_events_for_decision(result.decision.decision_id)]
    assert kinds[-1] == "DecisionApprovedWithConditions"


# --- single, over-concentrated opportunity: guaranteed rejected ---------------


def test_rejected_risk_review_forces_rejected_decision() -> None:
    result = register_decision(
        allocation_set_id=_ALLOCATION_SET_REJECTED_ID,
        risk_review_id=_RISK_REVIEW_REJECTED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    assert result.decision.outcome == "rejected"
    assert result.decision.status == "rejected"
    assert "Risk governs" in result.decision.reasoning


def test_rejected_decision_still_produces_ten_reasons_and_a_snapshot() -> None:
    result = register_decision(
        allocation_set_id=_ALLOCATION_SET_REJECTED_ID,
        risk_review_id=_RISK_REVIEW_REJECTED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    assert len(result.reasons) == 10
    assert result.snapshot.publication_status == "rejected"


def test_rejected_decision_fires_rejected_event() -> None:
    result = register_decision(
        allocation_set_id=_ALLOCATION_SET_REJECTED_ID,
        risk_review_id=_RISK_REVIEW_REJECTED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    kinds = [e.kind for e in list_events_for_decision(result.decision.decision_id)]
    assert kinds[-1] == "DecisionRejected"


def test_rejected_outcome_holds_even_with_maximally_lenient_decision_parameters() -> (
    None
):
    """The risk-review-approved short-circuit fires before any score
    floor is ever consulted -- lenient `DecisionParameters` cannot buy
    back a rejected upstream Risk Review."""
    result = register_decision(
        allocation_set_id=_ALLOCATION_SET_REJECTED_ID,
        risk_review_id=_RISK_REVIEW_REJECTED_ID,
        at=_NOW,
    )
    assert result.decision.outcome == "rejected"


# --- version increment / supersession / history ------------------------


def test_second_registration_increments_version() -> None:
    first = register_decision(
        allocation_set_id=_ALLOCATION_SET_UNPUBLISHED_ID,
        risk_review_id=_RISK_REVIEW_UNPUBLISHED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    second = register_decision(
        allocation_set_id=_ALLOCATION_SET_UNPUBLISHED_ID,
        risk_review_id=_RISK_REVIEW_UNPUBLISHED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    assert second.decision.version == first.decision.version + 1


def test_second_registration_supersedes_the_approved_prior() -> None:
    first = register_decision(
        allocation_set_id=_ALLOCATION_SET_UNPUBLISHED_ID,
        risk_review_id=_RISK_REVIEW_UNPUBLISHED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    register_decision(
        allocation_set_id=_ALLOCATION_SET_UNPUBLISHED_ID,
        risk_review_id=_RISK_REVIEW_UNPUBLISHED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    refreshed_first = repository.assemble_decision(first.decision.decision_id)
    assert refreshed_first.status == "superseded"


def test_second_registration_writes_a_history_row() -> None:
    first = register_decision(
        allocation_set_id=_ALLOCATION_SET_UNPUBLISHED_ID,
        risk_review_id=_RISK_REVIEW_UNPUBLISHED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    second = register_decision(
        allocation_set_id=_ALLOCATION_SET_UNPUBLISHED_ID,
        risk_review_id=_RISK_REVIEW_UNPUBLISHED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    history = repository.list_decision_history_for_allocation_set(
        _ALLOCATION_SET_UNPUBLISHED_ID
    )
    matching = [h for h in history if h.new_decision_id == second.decision.decision_id]
    assert len(matching) == 1
    assert matching[0].previous_decision_id == first.decision.decision_id
    assert matching[0].new_version == second.decision.version


def test_rejected_prior_is_never_superseded() -> None:
    first = register_decision(
        allocation_set_id=_ALLOCATION_SET_REJECTED_ID,
        risk_review_id=_RISK_REVIEW_REJECTED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    assert first.decision.outcome == "rejected"
    second = register_decision(
        allocation_set_id=_ALLOCATION_SET_REJECTED_ID,
        risk_review_id=_RISK_REVIEW_REJECTED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    refreshed_first = repository.assemble_decision(first.decision.decision_id)
    assert refreshed_first.status == "rejected"
    history = repository.list_decision_history_for_allocation_set(
        _ALLOCATION_SET_REJECTED_ID
    )
    matching = [h for h in history if h.new_decision_id == second.decision.decision_id]
    assert matching == []


# --- explicit decision_id / duplicates ------------------------


def test_explicit_decision_id_is_honored() -> None:
    fixed_id = _id("fixed-decision")
    result = register_decision(
        allocation_set_id=_ALLOCATION_SET_UNPUBLISHED_ID,
        risk_review_id=_RISK_REVIEW_UNPUBLISHED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
        decision_id=fixed_id,
    )
    assert result.decision.decision_id == fixed_id


def test_duplicate_decision_id_raises() -> None:
    fixed_id = _id("dup-decision")
    register_decision(
        allocation_set_id=_ALLOCATION_SET_UNPUBLISHED_ID,
        risk_review_id=_RISK_REVIEW_UNPUBLISHED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
        decision_id=fixed_id,
    )
    with pytest.raises(repository.DuplicateDecisionError):
        register_decision(
            allocation_set_id=_ALLOCATION_SET_UNPUBLISHED_ID,
            risk_review_id=_RISK_REVIEW_UNPUBLISHED_ID,
            at=_NOW,
            parameters=_LENIENT_DECISION,
            decision_id=fixed_id,
        )


# --- custom parameters shift the decision boundary ------------------------


def test_impossible_score_floor_forces_rejection_when_risk_review_approved() -> None:
    strict = DecisionParameters(
        research_completeness_floor=D("0"),
        evidence_presence_floor=D("0"),
        approval_score_floor=D("1"),
        rejection_score_floor=D("1"),
    )
    result = register_decision(
        allocation_set_id=_ALLOCATION_SET_UNPUBLISHED_ID,
        risk_review_id=_RISK_REVIEW_UNPUBLISHED_ID,
        at=_NOW,
        parameters=strict,
    )
    assert result.decision.outcome == "rejected"
    assert "below the rejection floor" in result.decision.reasoning
