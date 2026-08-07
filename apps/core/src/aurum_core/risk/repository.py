"""Persistence for the `risk` schema. Public interface — other modules
import from `aurum_core.risk`, never `aurum_core.risk.models`/`db`
directly.
"""

from datetime import UTC, datetime

from aurum_contracts import DecimalValue
from sqlalchemy import select

from aurum_core.risk.db import session_scope
from aurum_core.risk.decisions import RiskApproval, RiskDecision, RiskVeto
from aurum_core.risk.models import RiskDecisionRow


def persist_risk_decision(decision: RiskDecision) -> int:
    """Idempotent on `(candidate_params_hash, risk_profile_version)` —
    re-evaluating the identical candidate against the identical risk
    profile is deterministic (P-01) and must resolve to the same
    persisted row, never a duplicate (docs/02 P-06)."""
    with session_scope() as session:
        existing = session.execute(
            select(RiskDecisionRow).where(
                RiskDecisionRow.candidate_params_hash == decision.candidate_params_hash,
                RiskDecisionRow.risk_profile_version == decision.risk_profile_version,
            )
        ).scalar_one_or_none()
        if existing is not None:
            return existing.id

        if isinstance(decision, RiskApproval):
            row = RiskDecisionRow(
                candidate_params_hash=decision.candidate_params_hash,
                risk_profile_version=decision.risk_profile_version,
                decision="approved",
                reason_codes=None,
                approved_size_mantissa=decision.approved_size.mantissa,
                approved_size_scale=decision.approved_size.scale,
                approved_r_multiple_mantissa=decision.approved_r_multiple.mantissa,
                approved_r_multiple_scale=decision.approved_r_multiple.scale,
                account_state_ref=decision.account_state_ref,
                instrument_metadata_ref=decision.instrument_metadata_ref,
                cost_assumptions_ref=decision.cost_assumptions_ref,
                calculation_fingerprint=decision.calculation_fingerprint,
                entry_price_mantissa=decision.entry_price.mantissa,
                entry_price_scale=decision.entry_price.scale,
                stop_price_mantissa=decision.stop_price.mantissa,
                stop_price_scale=decision.stop_price.scale,
                target_price_mantissa=decision.target_price.mantissa,
                target_price_scale=decision.target_price.scale,
                stop_distance_mantissa=decision.stop_distance.mantissa,
                stop_distance_scale=decision.stop_distance.scale,
                risk_fraction_mantissa=decision.risk_fraction.mantissa,
                risk_fraction_scale=decision.risk_fraction.scale,
                cash_risk_mantissa=decision.cash_risk.mantissa,
                cash_risk_scale=decision.cash_risk.scale,
                estimated_execution_cost_mantissa=decision.estimated_execution_cost.mantissa,
                estimated_execution_cost_scale=decision.estimated_execution_cost.scale,
                margin_requirement_mantissa=decision.margin_requirement.mantissa,
                margin_requirement_scale=decision.margin_requirement.scale,
                resulting_total_open_risk_mantissa=decision.resulting_total_open_risk.mantissa,
                resulting_total_open_risk_scale=decision.resulting_total_open_risk.scale,
                evaluated_at=decision.evaluated_at,
                created_at=datetime.now(UTC),
                venue_profile_id=decision.venue_profile_id,
            )
        else:
            row = RiskDecisionRow(
                candidate_params_hash=decision.candidate_params_hash,
                risk_profile_version=decision.risk_profile_version,
                decision="vetoed",
                reason_codes=list(decision.reason_codes),
                daily_loss_limit_detail=(
                    list(decision.daily_loss_limit_detail)
                    if decision.daily_loss_limit_detail is not None
                    else None
                ),
                approved_size_mantissa=None,
                approved_size_scale=None,
                approved_r_multiple_mantissa=None,
                approved_r_multiple_scale=None,
                account_state_ref=decision.account_state_ref,
                calculation_fingerprint=decision.calculation_fingerprint,
                evaluated_at=decision.evaluated_at,
                created_at=datetime.now(UTC),
                venue_profile_id=decision.venue_profile_id,
                venue_constraint_violation_detail=(
                    list(decision.venue_constraint_violation_detail)
                    if decision.venue_constraint_violation_detail is not None
                    else None
                ),
            )
        session.add(row)
        session.flush()
        return row.id


def get_risk_decision(
    *, candidate_params_hash: str, risk_profile_version: str
) -> RiskDecision:
    with session_scope() as session:
        row = session.execute(
            select(RiskDecisionRow).where(
                RiskDecisionRow.candidate_params_hash == candidate_params_hash,
                RiskDecisionRow.risk_profile_version == risk_profile_version,
            )
        ).scalar_one_or_none()
        if row is None:
            raise LookupError(
                f"no risk_decision for candidate_params_hash={candidate_params_hash!r}, "
                f"risk_profile_version={risk_profile_version!r}"
            )
        return _row_to_decision(row)


def _row_to_decision(row: RiskDecisionRow) -> RiskDecision:
    if row.decision == "approved":
        assert row.approved_size_mantissa is not None
        assert row.approved_size_scale is not None
        assert row.approved_r_multiple_mantissa is not None
        assert row.approved_r_multiple_scale is not None
        assert row.account_state_ref is not None
        assert row.instrument_metadata_ref is not None
        assert row.cost_assumptions_ref is not None
        assert row.calculation_fingerprint is not None
        assert (
            row.entry_price_mantissa is not None and row.entry_price_scale is not None
        )
        assert row.stop_price_mantissa is not None and row.stop_price_scale is not None
        assert (
            row.target_price_mantissa is not None and row.target_price_scale is not None
        )
        assert (
            row.stop_distance_mantissa is not None
            and row.stop_distance_scale is not None
        )
        assert (
            row.risk_fraction_mantissa is not None
            and row.risk_fraction_scale is not None
        )
        assert row.cash_risk_mantissa is not None and row.cash_risk_scale is not None
        assert (
            row.estimated_execution_cost_mantissa is not None
            and row.estimated_execution_cost_scale is not None
        )
        assert (
            row.margin_requirement_mantissa is not None
            and row.margin_requirement_scale is not None
        )
        assert (
            row.resulting_total_open_risk_mantissa is not None
            and row.resulting_total_open_risk_scale is not None
        )
        return RiskApproval(
            candidate_params_hash=row.candidate_params_hash,
            risk_profile_version=row.risk_profile_version,
            approved_size=DecimalValue(
                mantissa=row.approved_size_mantissa, scale=row.approved_size_scale
            ),
            approved_r_multiple=DecimalValue(
                mantissa=row.approved_r_multiple_mantissa,
                scale=row.approved_r_multiple_scale,
            ),
            account_state_ref=row.account_state_ref,
            instrument_metadata_ref=row.instrument_metadata_ref,
            cost_assumptions_ref=row.cost_assumptions_ref,
            calculation_fingerprint=row.calculation_fingerprint,
            entry_price=DecimalValue(
                mantissa=row.entry_price_mantissa, scale=row.entry_price_scale
            ),
            stop_price=DecimalValue(
                mantissa=row.stop_price_mantissa, scale=row.stop_price_scale
            ),
            target_price=DecimalValue(
                mantissa=row.target_price_mantissa, scale=row.target_price_scale
            ),
            stop_distance=DecimalValue(
                mantissa=row.stop_distance_mantissa, scale=row.stop_distance_scale
            ),
            risk_fraction=DecimalValue(
                mantissa=row.risk_fraction_mantissa, scale=row.risk_fraction_scale
            ),
            cash_risk=DecimalValue(
                mantissa=row.cash_risk_mantissa, scale=row.cash_risk_scale
            ),
            estimated_execution_cost=DecimalValue(
                mantissa=row.estimated_execution_cost_mantissa,
                scale=row.estimated_execution_cost_scale,
            ),
            margin_requirement=DecimalValue(
                mantissa=row.margin_requirement_mantissa,
                scale=row.margin_requirement_scale,
            ),
            resulting_total_open_risk=DecimalValue(
                mantissa=row.resulting_total_open_risk_mantissa,
                scale=row.resulting_total_open_risk_scale,
            ),
            evaluated_at=row.evaluated_at,
            venue_profile_id=row.venue_profile_id,
        )
    assert row.reason_codes is not None
    return RiskVeto(
        candidate_params_hash=row.candidate_params_hash,
        risk_profile_version=row.risk_profile_version,
        reason_codes=tuple(row.reason_codes),
        account_state_ref=row.account_state_ref,
        calculation_fingerprint=row.calculation_fingerprint,
        evaluated_at=row.evaluated_at,
        daily_loss_limit_detail=(
            tuple(row.daily_loss_limit_detail)
            if row.daily_loss_limit_detail is not None
            else None
        ),
        venue_profile_id=row.venue_profile_id,
        venue_constraint_violation_detail=(
            tuple(row.venue_constraint_violation_detail)
            if row.venue_constraint_violation_detail is not None
            else None
        ),
    )
