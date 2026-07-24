"""`portfolio.decision_authorization.repository` tests. Requires a real
Postgres with migrations applied. `rank_opportunities()` is called
exactly once for this whole file (`[[aurum-test-isolation-pattern]]`).
Mirrors `test_portfolio_risk_governance_repository.py`.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio.capital_allocation import register_allocation_set
from aurum_core.portfolio.decision_authorization import repository
from aurum_core.portfolio.decision_authorization.generation import register_decision
from aurum_core.portfolio.decision_authorization.lifecycle_ops import publish_decision
from aurum_core.portfolio.decision_authorization.scoring import DecisionParameters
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


_POOL_APPROVABLE_IDS = tuple(_new_opportunity(i) for i in range(4))
_SINGLE_ID = _new_opportunity(0)

rank_opportunities(at=_NOW)

_CYCLE_REJECTED = register_allocation_set(
    at=_NOW, opportunity_ids=(_SINGLE_ID,), cash_reserve_weight=D("0.20")
)
_ALLOCATION_SET_REJECTED_ID = _CYCLE_REJECTED.allocation_set.allocation_set_id
_REVIEW_REJECTED = register_risk_review(
    allocation_set_id=_ALLOCATION_SET_REJECTED_ID, at=_NOW
)
_RISK_REVIEW_REJECTED_ID = _REVIEW_REJECTED.risk_review.risk_review_id
assert _REVIEW_REJECTED.decision.outcome == "rejected"

_CYCLE_APPROVABLE = register_allocation_set(
    at=_NOW, opportunity_ids=_POOL_APPROVABLE_IDS
)
_ALLOCATION_SET_APPROVABLE_ID = _CYCLE_APPROVABLE.allocation_set.allocation_set_id
_REVIEW_APPROVABLE = register_risk_review(
    allocation_set_id=_ALLOCATION_SET_APPROVABLE_ID, at=_NOW, parameters=_LENIENT_RISK
)
_RISK_REVIEW_APPROVABLE_ID = _REVIEW_APPROVABLE.risk_review.risk_review_id

_DECISION_APPROVABLE = register_decision(
    allocation_set_id=_ALLOCATION_SET_APPROVABLE_ID,
    risk_review_id=_RISK_REVIEW_APPROVABLE_ID,
    at=_NOW,
    parameters=_LENIENT_DECISION,
).decision
_DECISION_REJECTED = register_decision(
    allocation_set_id=_ALLOCATION_SET_REJECTED_ID,
    risk_review_id=_RISK_REVIEW_REJECTED_ID,
    at=_NOW,
    parameters=_LENIENT_DECISION,
).decision


# --- insert_decision / get_decision_row / assemble_decision ------


def test_insert_decision_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="decision_id"):
        repository.insert_decision(
            decision_id="   ",
            allocation_set_id="set-1",
            risk_review_id="review-1",
            version=1,
            parameters_version="v1",
            overall_decision_score=D("0.8"),
            assessments={},
            outcome="approved",
            reasoning="Approved.",
            created_at=_NOW,
        )


def test_insert_decision_rejects_version_below_one() -> None:
    with pytest.raises(ValueError, match="version"):
        repository.insert_decision(
            decision_id=_id(),
            allocation_set_id="set-1",
            risk_review_id="review-1",
            version=0,
            parameters_version="v1",
            overall_decision_score=D("0.8"),
            assessments={},
            outcome="approved",
            reasoning="Approved.",
            created_at=_NOW,
        )


def test_insert_decision_rejects_out_of_range_score() -> None:
    with pytest.raises(ValueError, match="overall_decision_score"):
        repository.insert_decision(
            decision_id=_id(),
            allocation_set_id="set-1",
            risk_review_id="review-1",
            version=1,
            parameters_version="v1",
            overall_decision_score=D("1.5"),
            assessments={},
            outcome="approved",
            reasoning="Approved.",
            created_at=_NOW,
        )


def test_insert_decision_rejects_blank_outcome() -> None:
    with pytest.raises(ValueError, match="outcome"):
        repository.insert_decision(
            decision_id=_id(),
            allocation_set_id="set-1",
            risk_review_id="review-1",
            version=1,
            parameters_version="v1",
            overall_decision_score=D("0.8"),
            assessments={},
            outcome="  ",
            reasoning="Approved.",
            created_at=_NOW,
        )


def test_insert_decision_rejects_blank_reasoning() -> None:
    with pytest.raises(ValueError, match="reasoning"):
        repository.insert_decision(
            decision_id=_id(),
            allocation_set_id="set-1",
            risk_review_id="review-1",
            version=1,
            parameters_version="v1",
            overall_decision_score=D("0.8"),
            assessments={},
            outcome="approved",
            reasoning="  ",
            created_at=_NOW,
        )


def test_insert_decision_duplicate_raises() -> None:
    fixed_id = _id("dup-decision")
    repository.insert_decision(
        decision_id=fixed_id,
        allocation_set_id="set-1",
        risk_review_id="review-1",
        version=1,
        parameters_version="v1",
        overall_decision_score=D("0.8"),
        assessments={},
        outcome="approved",
        reasoning="Approved.",
        created_at=_NOW,
    )
    with pytest.raises(repository.DuplicateDecisionError):
        repository.insert_decision(
            decision_id=fixed_id,
            allocation_set_id="set-1",
            risk_review_id="review-1",
            version=1,
            parameters_version="v1",
            overall_decision_score=D("0.8"),
            assessments={},
            outcome="approved",
            reasoning="Approved.",
            created_at=_NOW,
        )


def test_get_decision_row_returns_none_for_unknown_id() -> None:
    assert repository.get_decision_row(f"nonexistent-{uuid4().hex[:12]}") is None


def test_assemble_decision_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        repository.assemble_decision(f"nonexistent-{uuid4().hex[:12]}")


def test_assemble_decision_status_defaults_to_draft() -> None:
    fixed_id = _id("draft-decision")
    repository.insert_decision(
        decision_id=fixed_id,
        allocation_set_id="set-1",
        risk_review_id="review-1",
        version=1,
        parameters_version="v1",
        overall_decision_score=D("0.8"),
        assessments={"risk_approval": D("0.7")},
        outcome="approved",
        reasoning="Approved.",
        created_at=_NOW,
    )
    decision = repository.assemble_decision(fixed_id)
    assert decision.status == "draft"
    assert decision.assessments == {"risk_approval": D("0.7")}
    assert decision.outcome == "approved"


# --- insert_decision_reason / get_decision_reason_row / assemble ------


def test_insert_decision_reason_rejects_blank_reason_type() -> None:
    with pytest.raises(ValueError, match="reason_type"):
        repository.insert_decision_reason(
            decision_reason_id=_id(),
            decision_id="decision-1",
            reason_type="  ",
            value=D("0.5"),
            narrative="A narrative.",
            created_at=_NOW,
        )


def test_insert_decision_reason_rejects_blank_narrative() -> None:
    with pytest.raises(ValueError, match="narrative"):
        repository.insert_decision_reason(
            decision_reason_id=_id(),
            decision_id="decision-1",
            reason_type="risk_governance",
            value=D("0.5"),
            narrative="  ",
            created_at=_NOW,
        )


def test_insert_decision_reason_duplicate_raises() -> None:
    fixed_id = _id("dup-reason")
    repository.insert_decision_reason(
        decision_reason_id=fixed_id,
        decision_id="decision-1",
        reason_type="risk_governance",
        value=D("0.5"),
        narrative="A narrative.",
        created_at=_NOW,
    )
    with pytest.raises(repository.DuplicateDecisionReasonError):
        repository.insert_decision_reason(
            decision_reason_id=fixed_id,
            decision_id="decision-1",
            reason_type="risk_governance",
            value=D("0.5"),
            narrative="A narrative.",
            created_at=_NOW,
        )


def test_get_decision_reason_row_returns_none_for_unknown_id() -> None:
    assert repository.get_decision_reason_row(f"nonexistent-{uuid4().hex[:12]}") is None


def test_assemble_decision_reason_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        repository.assemble_decision_reason(f"nonexistent-{uuid4().hex[:12]}")


# --- insert_decision_snapshot / get_decision_snapshot_row / assemble ------


def test_insert_decision_snapshot_rejects_blank_summary() -> None:
    with pytest.raises(ValueError, match="summary"):
        repository.insert_decision_snapshot(
            decision_snapshot_id=_id(),
            decision_id="decision-1",
            summary="  ",
            supporting_evidence={},
            allocation_summary="alloc",
            risk_summary="risk",
            decision_reasoning="reasoning",
            publication_status="approved",
            created_at=_NOW,
        )


def test_insert_decision_snapshot_duplicate_raises() -> None:
    fixed_id = _id("dup-snapshot")
    repository.insert_decision_snapshot(
        decision_snapshot_id=fixed_id,
        decision_id=_id("decision"),
        summary="Summary.",
        supporting_evidence={"risk_governance": D("0.7")},
        allocation_summary="alloc",
        risk_summary="risk",
        decision_reasoning="reasoning",
        publication_status="approved",
        created_at=_NOW,
    )
    with pytest.raises(repository.DuplicateDecisionSnapshotError):
        repository.insert_decision_snapshot(
            decision_snapshot_id=fixed_id,
            decision_id=_id("decision"),
            summary="Summary.",
            supporting_evidence={},
            allocation_summary="alloc",
            risk_summary="risk",
            decision_reasoning="reasoning",
            publication_status="approved",
            created_at=_NOW,
        )


def test_get_decision_snapshot_row_returns_none_for_unknown_id() -> None:
    assert (
        repository.get_decision_snapshot_row(f"nonexistent-{uuid4().hex[:12]}") is None
    )


def test_assemble_decision_snapshot_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        repository.assemble_decision_snapshot(f"nonexistent-{uuid4().hex[:12]}")


def test_assemble_decision_snapshot_round_trips_decimal_supporting_evidence() -> None:
    fixed_id = _id("snapshot-roundtrip")
    repository.insert_decision_snapshot(
        decision_snapshot_id=fixed_id,
        decision_id=_id("decision"),
        summary="Summary.",
        supporting_evidence={"risk_governance": D("0.75")},
        allocation_summary="alloc",
        risk_summary="risk",
        decision_reasoning="reasoning",
        publication_status="approved",
        created_at=_NOW,
    )
    snapshot = repository.assemble_decision_snapshot(fixed_id)
    assert snapshot.supporting_evidence == {"risk_governance": D("0.75")}


def test_get_snapshot_for_decision_returns_none_when_absent() -> None:
    assert (
        repository.get_snapshot_for_decision(f"nonexistent-{uuid4().hex[:12]}") is None
    )


# --- insert_decision_history ------


def test_insert_decision_history_duplicate_raises() -> None:
    fixed_id = _id("dup-history")
    repository.insert_decision_history(
        decision_history_id=fixed_id,
        allocation_set_id="set-1",
        previous_decision_id="decision-1",
        new_decision_id="decision-2",
        previous_score=D("0.6"),
        new_score=D("0.8"),
        previous_outcome="approved_with_conditions",
        new_outcome="approved",
        new_version=2,
        recorded_at=_NOW,
    )
    with pytest.raises(repository.DuplicateDecisionHistoryError):
        repository.insert_decision_history(
            decision_history_id=fixed_id,
            allocation_set_id="set-1",
            previous_decision_id="decision-1",
            new_decision_id="decision-2",
            previous_score=D("0.6"),
            new_score=D("0.8"),
            previous_outcome="approved_with_conditions",
            new_outcome="approved",
            new_version=2,
            recorded_at=_NOW,
        )


def test_get_decision_history_row_returns_none_for_unknown_id() -> None:
    assert (
        repository.get_decision_history_row(f"nonexistent-{uuid4().hex[:12]}") is None
    )


def test_assemble_decision_history_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        repository.assemble_decision_history(f"nonexistent-{uuid4().hex[:12]}")


# --- insert_decision_audit / get_decision_audit_row / assemble ------


def test_insert_decision_audit_rejects_negative_ranking_count() -> None:
    with pytest.raises(ValueError, match="opportunity_ranking_count"):
        repository.insert_decision_audit(
            decision_audit_id=_id(),
            decision_id="decision-1",
            allocation_set_id="set-1",
            allocation_set_version=1,
            risk_review_id="review-1",
            risk_review_version=1,
            opportunity_ranking_count=-1,
            recorded_at=_NOW,
        )


def test_insert_decision_audit_duplicate_raises() -> None:
    fixed_id = _id("dup-audit")
    repository.insert_decision_audit(
        decision_audit_id=fixed_id,
        decision_id=_id("decision"),
        allocation_set_id="set-1",
        allocation_set_version=1,
        risk_review_id="review-1",
        risk_review_version=1,
        opportunity_ranking_count=4,
        recorded_at=_NOW,
    )
    with pytest.raises(repository.DuplicateDecisionAuditError):
        repository.insert_decision_audit(
            decision_audit_id=fixed_id,
            decision_id=_id("decision"),
            allocation_set_id="set-1",
            allocation_set_version=1,
            risk_review_id="review-1",
            risk_review_version=1,
            opportunity_ranking_count=4,
            recorded_at=_NOW,
        )


def test_get_decision_audit_row_returns_none_for_unknown_id() -> None:
    assert repository.get_decision_audit_row(f"nonexistent-{uuid4().hex[:12]}") is None


def test_assemble_decision_audit_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        repository.assemble_decision_audit(f"nonexistent-{uuid4().hex[:12]}")


def test_get_audit_for_decision_returns_none_when_absent() -> None:
    assert repository.get_audit_for_decision(f"nonexistent-{uuid4().hex[:12]}") is None


# --- higher-level retrieval, using the module fixture decisions ------


def test_list_all_decisions_includes_freshly_registered_one() -> None:
    all_ids = {d.decision_id for d in repository.list_all_decisions()}
    assert _DECISION_APPROVABLE.decision_id in all_ids


def test_list_decisions_by_status_approved_includes_the_approved_decision() -> None:
    approved_ids = {
        d.decision_id for d in repository.list_decisions_by_status("approved")
    }
    assert _DECISION_APPROVABLE.decision_id in approved_ids


def test_list_decisions_for_allocation_set_returns_every_version() -> None:
    second = register_decision(
        allocation_set_id=_ALLOCATION_SET_APPROVABLE_ID,
        risk_review_id=_RISK_REVIEW_APPROVABLE_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    ).decision
    versions = [
        d.version
        for d in repository.list_decisions_for_allocation_set(
            _ALLOCATION_SET_APPROVABLE_ID
        )
    ]
    assert _DECISION_APPROVABLE.version in versions
    assert second.version in versions


def test_get_latest_decision_returns_the_most_recently_created() -> None:
    """A far-future timestamp, not merely a fresh `datetime.now(UTC)` --
    order-independent regardless of sibling test-file execution order
    (`[[aurum-test-isolation-pattern]]`)."""
    later = datetime.now(UTC) + timedelta(days=3650)
    fresh = register_decision(
        allocation_set_id=_ALLOCATION_SET_APPROVABLE_ID,
        risk_review_id=_RISK_REVIEW_APPROVABLE_ID,
        at=later,
        parameters=_LENIENT_DECISION,
    ).decision
    latest = repository.get_latest_decision()
    assert latest is not None
    assert latest.decision_id == fresh.decision_id


def test_get_latest_decision_for_allocation_set_returns_highest_version() -> None:
    fresh = register_decision(
        allocation_set_id=_ALLOCATION_SET_APPROVABLE_ID,
        risk_review_id=_RISK_REVIEW_APPROVABLE_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    ).decision
    latest = repository.get_latest_decision_for_allocation_set(
        _ALLOCATION_SET_APPROVABLE_ID
    )
    assert latest is not None
    assert latest.decision_id == fresh.decision_id


def test_get_latest_decision_for_allocation_set_none_for_unknown_set() -> None:
    assert (
        repository.get_latest_decision_for_allocation_set(
            f"nonexistent-{uuid4().hex[:12]}"
        )
        is None
    )


def test_get_current_decision_for_allocation_set_is_the_supersedable_one() -> None:
    current = repository.get_current_decision_for_allocation_set(
        _ALLOCATION_SET_APPROVABLE_ID
    )
    assert current is not None
    assert current.status in ("draft", "evaluated", "approved", "published")


def test_get_current_decision_for_allocation_set_excludes_given_id() -> None:
    current = repository.get_current_decision_for_allocation_set(
        _ALLOCATION_SET_APPROVABLE_ID
    )
    assert current is not None
    excluded = repository.get_current_decision_for_allocation_set(
        _ALLOCATION_SET_APPROVABLE_ID, exclude_decision_id=current.decision_id
    )
    assert excluded is None or excluded.decision_id != current.decision_id


def test_get_current_decision_for_allocation_set_none_when_only_rejected() -> None:
    assert (
        repository.get_current_decision_for_allocation_set(_ALLOCATION_SET_REJECTED_ID)
        is None
    )


def test_get_decision_by_version_finds_the_right_one() -> None:
    decision = repository.get_decision_by_version(_ALLOCATION_SET_APPROVABLE_ID, 1)
    assert decision is not None
    assert decision.version == 1


def test_get_decision_by_version_returns_none_for_never_used_version() -> None:
    assert (
        repository.get_decision_by_version(_ALLOCATION_SET_APPROVABLE_ID, 999) is None
    )


def test_list_decisions_by_outcome_rejected() -> None:
    decisions = repository.list_decisions_by_outcome("rejected")
    decision_ids = {d.decision_id for d in decisions}
    assert _DECISION_REJECTED.decision_id in decision_ids


def test_list_published_decisions_includes_a_freshly_published_one() -> None:
    fresh = register_decision(
        allocation_set_id=_ALLOCATION_SET_APPROVABLE_ID,
        risk_review_id=_RISK_REVIEW_APPROVABLE_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    ).decision
    publish_decision(decision_id=fresh.decision_id, at=_NOW)
    published_ids = {d.decision_id for d in repository.list_published_decisions()}
    assert fresh.decision_id in published_ids


def test_list_published_decisions_excludes_merely_approved_ones() -> None:
    published_ids = {d.decision_id for d in repository.list_published_decisions()}
    assert _DECISION_APPROVABLE.decision_id not in published_ids


def test_list_rejected_decisions_only_rejected() -> None:
    rejected = repository.list_rejected_decisions()
    rejected_ids = {d.decision_id for d in rejected}
    assert _DECISION_REJECTED.decision_id in rejected_ids
    assert _DECISION_APPROVABLE.decision_id not in rejected_ids


def test_list_reasons_for_decision_returns_ten_rows() -> None:
    reasons = repository.list_reasons_for_decision(_DECISION_APPROVABLE.decision_id)
    assert len(reasons) == 10


def test_list_reasons_for_decision_empty_for_unknown_decision() -> None:
    assert repository.list_reasons_for_decision(f"nonexistent-{uuid4().hex[:12]}") == ()


def test_get_snapshot_for_decision_matches_generation_result() -> None:
    snapshot = repository.get_snapshot_for_decision(_DECISION_APPROVABLE.decision_id)
    assert snapshot is not None
    assert snapshot.decision_id == _DECISION_APPROVABLE.decision_id


def test_get_audit_for_decision_matches_generation_result() -> None:
    audit = repository.get_audit_for_decision(_DECISION_APPROVABLE.decision_id)
    assert audit is not None
    assert audit.decision_id == _DECISION_APPROVABLE.decision_id
    assert audit.allocation_set_id == _ALLOCATION_SET_APPROVABLE_ID


def test_list_decision_history_for_allocation_set_grows_across_registrations() -> None:
    before = len(
        repository.list_decision_history_for_allocation_set(
            _ALLOCATION_SET_APPROVABLE_ID
        )
    )
    register_decision(
        allocation_set_id=_ALLOCATION_SET_APPROVABLE_ID,
        risk_review_id=_RISK_REVIEW_APPROVABLE_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    after = len(
        repository.list_decision_history_for_allocation_set(
            _ALLOCATION_SET_APPROVABLE_ID
        )
    )
    assert after == before + 1


def test_list_decision_history_for_allocation_set_empty_for_never_reregistered() -> (
    None
):
    assert (
        repository.list_decision_history_for_allocation_set(_ALLOCATION_SET_REJECTED_ID)
        == ()
    )
