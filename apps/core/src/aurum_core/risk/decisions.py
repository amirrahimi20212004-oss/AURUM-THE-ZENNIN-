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


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskVeto:
    candidate_params_hash: str
    risk_profile_version: str
    reason_codes: tuple[str, ...]
    evaluated_at: datetime
    account_state_ref: str | None = None
    calculation_fingerprint: str | None = None

    def __post_init__(self) -> None:
        _require_nonempty(
            self.candidate_params_hash, field_name="candidate_params_hash"
        )
        _require_nonempty(self.risk_profile_version, field_name="risk_profile_version")
        require_utc(self.evaluated_at, field_name="evaluated_at")
        if len(self.reason_codes) == 0:
            raise ValueError("reason_codes must contain at least one entry")


RiskDecision = RiskApproval | RiskVeto
