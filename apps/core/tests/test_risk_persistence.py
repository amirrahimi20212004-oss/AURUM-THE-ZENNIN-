"""`risk.persist_risk_decision`/`get_risk_decision` — idempotency and
round-trip. Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from aurum_contracts import DecimalValue

from aurum_core.risk import (
    RiskApproval,
    RiskVeto,
    get_risk_decision,
    persist_risk_decision,
    reasons,
)

_NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def test_persist_risk_decision_veto_is_idempotent() -> None:
    veto = RiskVeto(
        candidate_params_hash=f"test-hash-{uuid4().hex[:12]}",
        risk_profile_version="test-v1",
        reason_codes=("TEST_REASON",),
        evaluated_at=_NOW,
    )
    first_id = persist_risk_decision(veto)
    second_id = persist_risk_decision(veto)
    assert first_id == second_id


def test_persist_and_get_risk_decision_veto_round_trips() -> None:
    veto = RiskVeto(
        candidate_params_hash=f"test-hash-{uuid4().hex[:12]}",
        risk_profile_version="test-v1",
        reason_codes=("TEST_REASON_A", "TEST_REASON_B"),
        evaluated_at=_NOW,
    )
    persist_risk_decision(veto)
    fetched = get_risk_decision(
        candidate_params_hash=veto.candidate_params_hash,
        risk_profile_version=veto.risk_profile_version,
    )
    assert isinstance(fetched, RiskVeto)
    assert fetched.reason_codes == ("TEST_REASON_A", "TEST_REASON_B")


def test_persist_and_get_risk_decision_veto_round_trips_daily_loss_limit_detail() -> (
    None
):
    """Milestone 15 Part D: `daily_loss_limit_detail` must survive a
    real persist/fetch round-trip, not just an in-memory dataclass."""
    veto = RiskVeto(
        candidate_params_hash=f"test-hash-{uuid4().hex[:12]}",
        risk_profile_version="test-v1",
        reason_codes=(reasons.DAILY_LOSS_LIMIT,),
        evaluated_at=_NOW,
        daily_loss_limit_detail=(
            reasons.DAILY_LOSS_LIMIT_DETAIL_DAILY,
            reasons.DAILY_LOSS_LIMIT_DETAIL_WEEKLY,
        ),
    )
    persist_risk_decision(veto)
    fetched = get_risk_decision(
        candidate_params_hash=veto.candidate_params_hash,
        risk_profile_version=veto.risk_profile_version,
    )
    assert isinstance(fetched, RiskVeto)
    assert fetched.daily_loss_limit_detail == (
        reasons.DAILY_LOSS_LIMIT_DETAIL_DAILY,
        reasons.DAILY_LOSS_LIMIT_DETAIL_WEEKLY,
    )


def test_persist_and_get_risk_decision_veto_without_daily_loss_limit_detail_stays_none() -> (
    None
):
    veto = RiskVeto(
        candidate_params_hash=f"test-hash-{uuid4().hex[:12]}",
        risk_profile_version="test-v1",
        reason_codes=("TEST_REASON",),
        evaluated_at=_NOW,
    )
    persist_risk_decision(veto)
    fetched = get_risk_decision(
        candidate_params_hash=veto.candidate_params_hash,
        risk_profile_version=veto.risk_profile_version,
    )
    assert isinstance(fetched, RiskVeto)
    assert fetched.daily_loss_limit_detail is None


def test_persist_and_get_risk_decision_approval_round_trips() -> None:
    zero = DecimalValue.from_str("0")
    approval = RiskApproval(
        candidate_params_hash=f"test-hash-{uuid4().hex[:12]}",
        risk_profile_version="test-v1",
        approved_size=DecimalValue.from_str("1.5"),
        approved_r_multiple=DecimalValue.from_str("2.0"),
        evaluated_at=_NOW,
        account_state_ref="ref",
        instrument_metadata_ref="ref",
        cost_assumptions_ref="ref",
        entry_price=DecimalValue.from_str("1900.00"),
        stop_price=DecimalValue.from_str("1895.00"),
        target_price=DecimalValue.from_str("1910.00"),
        stop_distance=DecimalValue.from_str("5.00"),
        risk_fraction=zero,
        cash_risk=zero,
        estimated_execution_cost=zero,
        margin_requirement=zero,
        resulting_total_open_risk=zero,
        calculation_fingerprint="fp",
    )
    persist_risk_decision(approval)
    fetched = get_risk_decision(
        candidate_params_hash=approval.candidate_params_hash,
        risk_profile_version=approval.risk_profile_version,
    )
    assert isinstance(fetched, RiskApproval)
    assert fetched.approved_size.to_decimal() == approval.approved_size.to_decimal()
    assert (
        fetched.approved_r_multiple.to_decimal()
        == approval.approved_r_multiple.to_decimal()
    )


def test_get_risk_decision_raises_for_unknown() -> None:
    with pytest.raises(LookupError):
        get_risk_decision(
            candidate_params_hash="never-existed", risk_profile_version="test-v1"
        )


def test_same_hash_different_profile_versions_are_distinct_rows() -> None:
    shared_hash = f"test-hash-{uuid4().hex[:12]}"
    veto_a = RiskVeto(
        candidate_params_hash=shared_hash,
        risk_profile_version="profile-a",
        reason_codes=("X",),
        evaluated_at=_NOW,
    )
    veto_b = RiskVeto(
        candidate_params_hash=shared_hash,
        risk_profile_version="profile-b",
        reason_codes=("Y",),
        evaluated_at=_NOW,
    )
    persist_risk_decision(veto_a)
    persist_risk_decision(veto_b)
    fetched_a = get_risk_decision(
        candidate_params_hash=shared_hash, risk_profile_version="profile-a"
    )
    fetched_b = get_risk_decision(
        candidate_params_hash=shared_hash, risk_profile_version="profile-b"
    )
    assert isinstance(fetched_a, RiskVeto) and fetched_a.reason_codes == ("X",)
    assert isinstance(fetched_b, RiskVeto) and fetched_b.reason_codes == ("Y",)
