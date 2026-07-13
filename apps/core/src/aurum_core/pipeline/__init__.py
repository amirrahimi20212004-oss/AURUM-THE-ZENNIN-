"""pipeline — Ultron Coordinator: per-candle state machine, health gates,
MarketView construction, reproducibility fingerprints (docs/03 §5.3).
See README.md. Sole owner of the `decisions` schema (ADR-0006).

Milestone 4: strategy invocation, feature/regime consultation, and risk
evaluation are real (`TradeSink` is injected — see `trade_sink.py` — so
what happens to an *approved* candidate stays outside this module, per
P-03). Signal publication itself (`signals`) still does not exist —
out of scope.

Public interface (import from here, not `aurum_core.pipeline.models`/
`db`/`repository` directly):
"""

from aurum_core.pipeline.candidates import (
    EvaluatedSetupCandidate,
    evaluate_candidate_reference,
)
from aurum_core.pipeline.coordinator import UltronCoordinator
from aurum_core.pipeline.eligibility import (
    EligibilityContext,
    EligibilityResult,
    EligibilityStatus,
    evaluate_eligibility,
)
from aurum_core.pipeline.fingerprint import ReproducibilityFingerprint
from aurum_core.pipeline.ranking import (
    RANKING_POLICY_VERSION,
    OpportunityRankingResult,
    RankedCandidate,
    RankingCandidateInput,
    RankingOutcomeStatus,
    rank_opportunities,
)
from aurum_core.pipeline.replay_runner import run_replay
from aurum_core.pipeline.repository import (
    get_fingerprint,
    get_no_trade_reason_codes,
    get_risk_decision_ref,
    get_setup_candidate,
    list_eligibility_results,
    list_ranking_results,
    list_setup_candidates,
    list_setup_candidates_for_strategy,
    list_validation_results,
    record_eligibility_result,
    record_ranking_result,
    record_validation_result,
)
from aurum_core.pipeline.strategy_bootstrap import (
    bootstrap_failed_breakout_parameters,
    bootstrap_opening_drive_parameters,
    bootstrap_strategy_registry,
    bootstrap_trend_pullback_parameters,
    build_strategy_registry,
    resolve_failed_breakout_parameters,
    resolve_opening_drive_parameters,
    resolve_trend_pullback_parameters,
)
from aurum_core.pipeline.trade_sink import TradeSink
from aurum_core.pipeline.validation import (
    ValidationContext,
    ValidationResult,
    validate_candidate,
)

__all__ = [
    "RANKING_POLICY_VERSION",
    "EligibilityContext",
    "EligibilityResult",
    "EligibilityStatus",
    "EvaluatedSetupCandidate",
    "OpportunityRankingResult",
    "RankedCandidate",
    "RankingCandidateInput",
    "RankingOutcomeStatus",
    "ReproducibilityFingerprint",
    "TradeSink",
    "UltronCoordinator",
    "ValidationContext",
    "ValidationResult",
    "bootstrap_failed_breakout_parameters",
    "bootstrap_opening_drive_parameters",
    "bootstrap_strategy_registry",
    "bootstrap_trend_pullback_parameters",
    "build_strategy_registry",
    "evaluate_candidate_reference",
    "evaluate_eligibility",
    "get_fingerprint",
    "get_no_trade_reason_codes",
    "get_risk_decision_ref",
    "get_setup_candidate",
    "list_eligibility_results",
    "list_ranking_results",
    "list_setup_candidates",
    "list_setup_candidates_for_strategy",
    "list_validation_results",
    "rank_opportunities",
    "record_eligibility_result",
    "record_ranking_result",
    "record_validation_result",
    "resolve_failed_breakout_parameters",
    "resolve_opening_drive_parameters",
    "resolve_trend_pullback_parameters",
    "run_replay",
    "validate_candidate",
]
