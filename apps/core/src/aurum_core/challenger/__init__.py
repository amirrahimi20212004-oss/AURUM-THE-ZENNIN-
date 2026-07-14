"""challenger — the Champion-Challenger Research Laboratory (Milestone
14): the deterministic scientific-experimentation framework every
future strategy-parameter improvement must pass through before it can
ever be considered for promotion. "AI proposes. Deterministic research
validates. Human approves." — never violated: this module never
modifies a live strategy, never promotes automatically, and never
allows a challenger that varies more than one parameter from its
champion. Owns schema `challenger`. See README.md for full status.

Public interface — import from here, not the submodules directly.
"""

from aurum_core.challenger.challengers import (
    Challenger,
    ChallengerError,
    compute_challenger_fingerprint,
    create_challenger,
    get_challenger,
    list_challengers_for_champion,
    validate_single_variable_diff,
)
from aurum_core.challenger.champions import (
    Champion,
    ChampionError,
    compute_champion_fingerprint,
    create_promoted_champion,
    get_champion,
    get_current_champion,
    list_champions_for_strategy,
    seed_initial_champion,
)
from aurum_core.challenger.comparison import (
    ComparisonReport,
    generate_comparison_report,
    get_latest_comparison_report,
)
from aurum_core.challenger.eligibility import (
    EligibilityAssessment,
    EligibilityStatus,
    EligibilityTier,
    evaluate_paper_eligibility,
    evaluate_shadow_eligibility,
)
from aurum_core.challenger.lifecycle import (
    Disposition,
    LifecycleError,
    LifecycleStatus,
    archive_challenger,
    get_disposition,
    get_status,
    list_status_history,
    record_initial_draft,
    record_status_change,
)
from aurum_core.challenger.metrics import compute_session_breakdown
from aurum_core.challenger.promotion import (
    ChallengerPromotionDecision,
    PromotionDecision,
    PromotionError,
    evaluate_promotion_decision,
    get_latest_promotion_decision,
    promote_challenger,
    record_promotion_decision,
)
from aurum_core.challenger.validation_pipeline import (
    ChallengerValidationError,
    ChallengerValidationResult,
    ExperimentVersions,
    run_challenger_validation,
)

__all__ = [
    "Challenger",
    "ChallengerError",
    "ChallengerPromotionDecision",
    "ChallengerValidationError",
    "ChallengerValidationResult",
    "Champion",
    "ChampionError",
    "ComparisonReport",
    "Disposition",
    "EligibilityAssessment",
    "EligibilityStatus",
    "EligibilityTier",
    "ExperimentVersions",
    "LifecycleError",
    "LifecycleStatus",
    "PromotionDecision",
    "PromotionError",
    "archive_challenger",
    "compute_challenger_fingerprint",
    "compute_champion_fingerprint",
    "compute_session_breakdown",
    "create_challenger",
    "create_promoted_champion",
    "evaluate_paper_eligibility",
    "evaluate_promotion_decision",
    "evaluate_shadow_eligibility",
    "generate_comparison_report",
    "get_challenger",
    "get_champion",
    "get_current_champion",
    "get_disposition",
    "get_latest_comparison_report",
    "get_latest_promotion_decision",
    "get_status",
    "list_challengers_for_champion",
    "list_champions_for_strategy",
    "list_status_history",
    "promote_challenger",
    "record_initial_draft",
    "record_promotion_decision",
    "record_status_change",
    "run_challenger_validation",
    "seed_initial_champion",
    "validate_single_variable_diff",
]
