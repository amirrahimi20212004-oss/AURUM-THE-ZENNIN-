"""risk — Risk Engine: `RiskEvaluator` protocol, hash-bound
`RiskApproval`/`RiskVeto` records, structural veto authority (docs/02
P-05). Owns schema `risk`. See README.md for Milestone 4 status: the
protocol and persistence are real; the one shipped evaluator
(`AlwaysVetoRiskEvaluator`) vetoes everything because B-04/B-05/DOC-09
remain open — there is no approved sizing model to apply.

Public interface — import from here, not the submodules directly.
"""

from aurum_core.risk.decisions import RiskApproval, RiskDecision, RiskVeto
from aurum_core.risk.identity import compute_candidate_params_hash
from aurum_core.risk.protocol import RiskEvaluator
from aurum_core.risk.reference import (
    NO_APPROVED_RISK_PROFILE_VERSION,
    AlwaysVetoRiskEvaluator,
)
from aurum_core.risk.repository import get_risk_decision, persist_risk_decision
from aurum_core.risk.types import CandidateLike

__all__ = [
    "NO_APPROVED_RISK_PROFILE_VERSION",
    "AlwaysVetoRiskEvaluator",
    "CandidateLike",
    "RiskApproval",
    "RiskDecision",
    "RiskEvaluator",
    "RiskVeto",
    "compute_candidate_params_hash",
    "get_risk_decision",
    "persist_risk_decision",
]
