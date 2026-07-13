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
        candidate_params_hash = compute_candidate_params_hash(candidate)
        zero = DecimalValue.from_str("0")
        return RiskApproval(
            candidate_params_hash=candidate_params_hash,
            risk_profile_version=self.risk_profile_version,
            approved_size=self.approved_size,
            approved_r_multiple=DecimalValue.from_decimal(
                candidate.planned_r_multiple, scale=4
            ),
            account_state_ref="test-fixture-no-account-state",
            instrument_metadata_ref="test-fixture-no-instrument-metadata",
            cost_assumptions_ref="test-fixture-no-cost-assumptions",
            entry_price=candidate.entry_price,
            stop_price=candidate.stop_price,
            target_price=candidate.target_price,
            stop_distance=DecimalValue.from_decimal(
                abs(
                    candidate.entry_price.to_decimal()
                    - candidate.stop_price.to_decimal()
                ),
                scale=candidate.entry_price.scale,
            ),
            risk_fraction=zero,
            cash_risk=zero,
            estimated_execution_cost=zero,
            margin_requirement=zero,
            resulting_total_open_risk=zero,
            calculation_fingerprint=f"test-fixture-fingerprint-{candidate_params_hash}",
            evaluated_at=evaluation_time,
        )
