"""`RiskApproval` / `RiskVeto` — the Risk Engine's structured output
(docs/03 §8: "Emits either an approval record — content-hash bound to
the exact candidate parameters... — or a veto record with
machine-readable reason codes"). Plain, immutable dataclasses; no free
text (P-04 — narrative belongs to the AI plane, which cannot write
here).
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

    def __post_init__(self) -> None:
        _require_nonempty(
            self.candidate_params_hash, field_name="candidate_params_hash"
        )
        _require_nonempty(self.risk_profile_version, field_name="risk_profile_version")
        require_utc(self.evaluated_at, field_name="evaluated_at")


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskVeto:
    candidate_params_hash: str
    risk_profile_version: str
    reason_codes: tuple[str, ...]
    evaluated_at: datetime

    def __post_init__(self) -> None:
        _require_nonempty(
            self.candidate_params_hash, field_name="candidate_params_hash"
        )
        _require_nonempty(self.risk_profile_version, field_name="risk_profile_version")
        require_utc(self.evaluated_at, field_name="evaluated_at")
        if len(self.reason_codes) == 0:
            raise ValueError("reason_codes must contain at least one entry")


RiskDecision = RiskApproval | RiskVeto
