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
                evaluated_at=decision.evaluated_at,
                created_at=datetime.now(UTC),
            )
        else:
            row = RiskDecisionRow(
                candidate_params_hash=decision.candidate_params_hash,
                risk_profile_version=decision.risk_profile_version,
                decision="vetoed",
                reason_codes=list(decision.reason_codes),
                approved_size_mantissa=None,
                approved_size_scale=None,
                approved_r_multiple_mantissa=None,
                approved_r_multiple_scale=None,
                evaluated_at=decision.evaluated_at,
                created_at=datetime.now(UTC),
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
            evaluated_at=row.evaluated_at,
        )
    assert row.reason_codes is not None
    return RiskVeto(
        candidate_params_hash=row.candidate_params_hash,
        risk_profile_version=row.risk_profile_version,
        reason_codes=tuple(row.reason_codes),
        evaluated_at=row.evaluated_at,
    )
