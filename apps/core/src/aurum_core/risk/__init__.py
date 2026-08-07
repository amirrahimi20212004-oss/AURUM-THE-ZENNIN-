"""risk — Risk Engine: `RiskEvaluator` protocol, hash-bound
`RiskApproval`/`RiskVeto` records, structural veto authority (docs/02
P-05). Owns schema `risk`. See README.md for status: the protocol and
persistence are real; `AlwaysVetoRiskEvaluator` remains the platform's
only *live* evaluator (B-04/B-05 remain open — no real broker/account
exists). Milestone 10 (`docs/08`/`docs/09`) adds `DeterministicRiskEvaluator`
— a real, deterministic, research-scoped sizing/veto evaluator, never
wired into any live/default code path.

Public interface — import from here, not the submodules directly.
"""

from aurum_core.risk import reasons as reasons
from aurum_core.risk.account import (
    AccountState,
    CostAssumptions,
    InstrumentMetadata,
    OpenExposure,
    PortfolioState,
)
from aurum_core.risk.decisions import RiskApproval, RiskDecision, RiskVeto
from aurum_core.risk.evaluator import DeterministicRiskEvaluator
from aurum_core.risk.identity import (
    compute_account_state_ref,
    compute_candidate_params_hash,
    compute_cost_assumptions_ref,
    compute_instrument_metadata_ref,
    compute_risk_calculation_fingerprint,
)
from aurum_core.risk.profile import (
    RESEARCH_RISK_PROFILE_VERSION,
    RiskProfile,
    research_risk_profile,
    with_assigned_capital_budget,
)
from aurum_core.risk.protocol import RiskEvaluator
from aurum_core.risk.reference import (
    NO_APPROVED_RISK_PROFILE_VERSION,
    AlwaysVetoRiskEvaluator,
)
from aurum_core.risk.repository import get_risk_decision, persist_risk_decision
from aurum_core.risk.types import CandidateLike
from aurum_core.risk.venue import VenueConstraintCheck, VenueProfile

__all__ = [
    "NO_APPROVED_RISK_PROFILE_VERSION",
    "RESEARCH_RISK_PROFILE_VERSION",
    "AccountState",
    "AlwaysVetoRiskEvaluator",
    "CandidateLike",
    "CostAssumptions",
    "DeterministicRiskEvaluator",
    "InstrumentMetadata",
    "OpenExposure",
    "PortfolioState",
    "RiskApproval",
    "RiskDecision",
    "RiskEvaluator",
    "RiskProfile",
    "RiskVeto",
    "VenueConstraintCheck",
    "VenueProfile",
    "compute_account_state_ref",
    "compute_candidate_params_hash",
    "compute_cost_assumptions_ref",
    "compute_instrument_metadata_ref",
    "compute_risk_calculation_fingerprint",
    "get_risk_decision",
    "persist_risk_decision",
    "reasons",
    "research_risk_profile",
    "with_assigned_capital_budget",
]
