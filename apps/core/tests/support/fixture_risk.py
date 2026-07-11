"""A test-only `RiskEvaluator` that approves — exercising the
execution-simulation code path, which the one production evaluator
(`risk.AlwaysVetoRiskEvaluator`) can never reach (B-04/B-05/DOC-09 open).
Not importable from production code, same convention as
`marketdata_fake_adapter.py`/`fixture_strategies.py`.
"""

from dataclasses import dataclass, field
from datetime import datetime

from aurum_contracts import DecimalValue

from aurum_core.risk import RiskApproval, compute_candidate_params_hash
from aurum_core.risk.types import CandidateLike


@dataclass(slots=True)
class AlwaysApproveRiskEvaluator:
    risk_profile_version: str = "test-fixture-always-approve-v1"
    approved_size: DecimalValue = field(
        default_factory=lambda: DecimalValue.from_str("1")
    )

    def evaluate(
        self, candidate: CandidateLike, *, evaluation_time: datetime
    ) -> RiskApproval:
        return RiskApproval(
            candidate_params_hash=compute_candidate_params_hash(candidate),
            risk_profile_version=self.risk_profile_version,
            approved_size=self.approved_size,
            approved_r_multiple=DecimalValue.from_decimal(
                candidate.planned_r_multiple, scale=4
            ),
            evaluated_at=evaluation_time,
        )
