"""`risk` — `RiskApproval`/`RiskVeto` validation, candidate-hash
determinism, and the one production evaluator (`AlwaysVetoRiskEvaluator`,
docs/02 P-05/P-08). Pure, no database required.
"""

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from aurum_contracts import DecimalValue

from aurum_core.risk import (
    NO_APPROVED_RISK_PROFILE_VERSION,
    AlwaysVetoRiskEvaluator,
    RiskApproval,
    RiskVeto,
    compute_candidate_params_hash,
    reasons,
)

_NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


class _Candidate:
    strategy_id = "test-strategy"
    strategy_version = "v1"
    direction = "long"
    entry_price = DecimalValue.from_str("1900.00")
    stop_price = DecimalValue.from_str("1895.00")
    target_price = DecimalValue.from_str("1910.00")

    @property
    def planned_r_multiple(self) -> Decimal:
        return Decimal("2")


def test_risk_veto_requires_at_least_one_reason_code() -> None:
    with pytest.raises(ValueError, match="reason_codes"):
        RiskVeto(
            candidate_params_hash="h",
            risk_profile_version="v1",
            reason_codes=(),
            evaluated_at=_NOW,
        )


# --- daily_loss_limit_detail (Milestone 15 Part D) --------------------------


def test_daily_loss_limit_detail_defaults_to_none() -> None:
    veto = RiskVeto(
        candidate_params_hash="h",
        risk_profile_version="v1",
        reason_codes=(reasons.SIZE_BELOW_MINIMUM,),
        evaluated_at=_NOW,
    )
    assert veto.daily_loss_limit_detail is None


def test_daily_loss_limit_detail_rejects_empty_tuple() -> None:
    with pytest.raises(ValueError, match="daily_loss_limit_detail"):
        RiskVeto(
            candidate_params_hash="h",
            risk_profile_version="v1",
            reason_codes=(reasons.DAILY_LOSS_LIMIT,),
            evaluated_at=_NOW,
            daily_loss_limit_detail=(),
        )


def test_daily_loss_limit_detail_rejects_being_set_without_the_top_level_code() -> None:
    with pytest.raises(ValueError, match="daily_loss_limit_detail"):
        RiskVeto(
            candidate_params_hash="h",
            risk_profile_version="v1",
            reason_codes=(reasons.SIZE_BELOW_MINIMUM,),
            evaluated_at=_NOW,
            daily_loss_limit_detail=(reasons.DAILY_LOSS_LIMIT_DETAIL_DAILY,),
        )


def test_daily_loss_limit_detail_is_accepted_alongside_the_top_level_code() -> None:
    veto = RiskVeto(
        candidate_params_hash="h",
        risk_profile_version="v1",
        reason_codes=(reasons.DAILY_LOSS_LIMIT,),
        evaluated_at=_NOW,
        daily_loss_limit_detail=(
            reasons.DAILY_LOSS_LIMIT_DETAIL_DAILY,
            reasons.DAILY_LOSS_LIMIT_DETAIL_WEEKLY,
        ),
    )
    assert veto.daily_loss_limit_detail == (
        reasons.DAILY_LOSS_LIMIT_DETAIL_DAILY,
        reasons.DAILY_LOSS_LIMIT_DETAIL_WEEKLY,
    )


def test_risk_approval_rejects_empty_hash() -> None:
    zero = DecimalValue.from_str("0")
    with pytest.raises(ValueError, match="candidate_params_hash"):
        RiskApproval(
            candidate_params_hash="",
            risk_profile_version="v1",
            approved_size=DecimalValue.from_str("1"),
            approved_r_multiple=DecimalValue.from_str("2"),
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


def test_compute_candidate_params_hash_is_deterministic() -> None:
    candidate = _Candidate()
    assert compute_candidate_params_hash(candidate) == compute_candidate_params_hash(
        candidate
    )


def test_compute_candidate_params_hash_changes_with_entry_price() -> None:
    candidate_a = _Candidate()

    class _CandidateB(_Candidate):
        entry_price = DecimalValue.from_str("1901.00")

    assert compute_candidate_params_hash(candidate_a) != compute_candidate_params_hash(
        _CandidateB()
    )


def test_always_veto_evaluator_always_vetoes() -> None:
    evaluator = AlwaysVetoRiskEvaluator()
    decision = evaluator.evaluate(_Candidate(), evaluation_time=_NOW)
    assert isinstance(decision, RiskVeto)
    assert decision.reason_codes == ("NO_APPROVED_RISK_PROFILE",)
    assert decision.risk_profile_version == NO_APPROVED_RISK_PROFILE_VERSION


def test_always_veto_evaluator_hash_matches_pure_function() -> None:
    candidate = _Candidate()
    decision = AlwaysVetoRiskEvaluator().evaluate(candidate, evaluation_time=_NOW)
    assert decision.candidate_params_hash == compute_candidate_params_hash(candidate)
