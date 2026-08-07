"""`RiskApproval` / `RiskVeto` — the Risk Engine's structured output
(docs/03 §8: "Emits either an approval record — content-hash bound to
the exact candidate parameters... — or a veto record with
machine-readable reason codes"). Plain, immutable dataclasses; no free
text (P-04 — narrative belongs to the AI plane, which cannot write
here).

Milestone 10 (`docs/09` Part E) extends `RiskApproval` with the
sizing/cost/exposure fields a real evaluator computes — every field
here is either genuinely new information (not recoverable from
`candidate_params_hash`, which is a one-way hash) or a field that
already existed (`approved_size`, `approved_r_multiple`); no field is
added speculatively where an existing one already serves the purpose.
`RiskVeto` gains two *optional* audit fields, populated only when the
inputs needed to compute them were themselves available (`docs/09`
§6) — never fabricated when a precondition itself is what failed.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_contracts import DecimalValue

from aurum_core.common.time import require_utc
from aurum_core.risk.reasons import DAILY_LOSS_LIMIT, VENUE_CONSTRAINT_VIOLATION


def _require_nonempty(value: str, *, field_name: str) -> None:
    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskApproval:
    candidate_params_hash: str
    risk_profile_version: str
    approved_size: DecimalValue
    approved_r_multiple: DecimalValue
    evaluated_at: datetime
    account_state_ref: str
    instrument_metadata_ref: str
    cost_assumptions_ref: str
    entry_price: DecimalValue
    stop_price: DecimalValue
    target_price: DecimalValue
    stop_distance: DecimalValue
    risk_fraction: DecimalValue
    cash_risk: DecimalValue
    estimated_execution_cost: DecimalValue
    margin_requirement: DecimalValue
    resulting_total_open_risk: DecimalValue
    calculation_fingerprint: str
    venue_profile_id: str | None = None
    """Milestone 67 (`docs/09` §11) — which `risk.venue.VenueProfile`
    (if any) this decision was evaluated against, the same audit-trail
    role `risk_profile_version` already plays for the `RiskProfile`.
    `None` whenever no venue profile was supplied — never fabricated."""

    def __post_init__(self) -> None:
        _require_nonempty(
            self.candidate_params_hash, field_name="candidate_params_hash"
        )
        _require_nonempty(self.risk_profile_version, field_name="risk_profile_version")
        _require_nonempty(self.account_state_ref, field_name="account_state_ref")
        _require_nonempty(
            self.instrument_metadata_ref, field_name="instrument_metadata_ref"
        )
        _require_nonempty(self.cost_assumptions_ref, field_name="cost_assumptions_ref")
        _require_nonempty(
            self.calculation_fingerprint, field_name="calculation_fingerprint"
        )
        require_utc(self.evaluated_at, field_name="evaluated_at")
        if self.venue_profile_id is not None and not self.venue_profile_id.strip():
            raise ValueError("venue_profile_id must be None or a non-empty string")


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskVeto:
    candidate_params_hash: str
    risk_profile_version: str
    reason_codes: tuple[str, ...]
    evaluated_at: datetime
    account_state_ref: str | None = None
    calculation_fingerprint: str | None = None
    daily_loss_limit_detail: tuple[str, ...] | None = None
    """Milestone 15 Part D (`risk.reasons.ALL_DAILY_LOSS_LIMIT_DETAIL_VALUES`).
    `docs/09` §5.5/§6 deliberately shares the single `DAILY_LOSS_LIMIT`
    code across three structurally distinct conditions (today's realised
    loss, this week's realised loss, today's full-risk-loss streak) —
    `docs/09` §6's 22-code veto-reason list is frozen (AC-09-4) and this
    field does not add to it. Makes which sub-condition(s) actually
    fired directly observable on the veto record itself, rather than
    only recoverable by re-fetching the referenced account/portfolio
    snapshot and re-running §5.5's comparisons. `None` whenever
    `DAILY_LOSS_LIMIT` itself did not fire — never fabricated, exactly
    like `account_state_ref`/`calculation_fingerprint` above."""
    venue_profile_id: str | None = None
    # Milestone 67 (docs/09 §11) -- same role as RiskApproval.venue_profile_id
    # above. Populated whenever a VenueProfile was supplied to the
    # evaluator, regardless of whether venue_constraint_violation_detail
    # itself is populated (a supplied-but-not-violated venue profile is
    # still the profile this decision was evaluated against).
    venue_constraint_violation_detail: tuple[str, ...] | None = None
    # Milestone 67 (docs/09 §11) -- mirrors daily_loss_limit_detail's exact
    # shape and validation rules. Which risk.venue.VenueConstraintCheck.
    # check(...) short violation code(s) actually fired, populated only
    # when VENUE_CONSTRAINT_VIOLATION is one of reason_codes. Deliberately
    # an open, undeclared vocabulary (unlike ALL_DAILY_LOSS_LIMIT_DETAIL_
    # VALUES's closed triad) -- venue constraint types are inherently
    # open-ended; see risk.venue.

    def __post_init__(self) -> None:
        _require_nonempty(
            self.candidate_params_hash, field_name="candidate_params_hash"
        )
        _require_nonempty(self.risk_profile_version, field_name="risk_profile_version")
        require_utc(self.evaluated_at, field_name="evaluated_at")
        if len(self.reason_codes) == 0:
            raise ValueError("reason_codes must contain at least one entry")
        if self.daily_loss_limit_detail is not None and (
            len(self.daily_loss_limit_detail) == 0
        ):
            raise ValueError(
                "daily_loss_limit_detail must be None or a non-empty tuple"
            )
        if (
            self.daily_loss_limit_detail is not None
            and DAILY_LOSS_LIMIT not in self.reason_codes
        ):
            raise ValueError(
                "daily_loss_limit_detail must be None unless DAILY_LOSS_LIMIT "
                "is one of reason_codes"
            )
        if self.venue_profile_id is not None and not self.venue_profile_id.strip():
            raise ValueError("venue_profile_id must be None or a non-empty string")
        if self.venue_constraint_violation_detail is not None and (
            len(self.venue_constraint_violation_detail) == 0
        ):
            raise ValueError(
                "venue_constraint_violation_detail must be None or a non-empty tuple"
            )
        if (
            self.venue_constraint_violation_detail is not None
            and VENUE_CONSTRAINT_VIOLATION not in self.reason_codes
        ):
            raise ValueError(
                "venue_constraint_violation_detail must be None unless "
                "VENUE_CONSTRAINT_VIOLATION is one of reason_codes"
            )


RiskDecision = RiskApproval | RiskVeto
