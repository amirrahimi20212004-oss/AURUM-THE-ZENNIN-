"""research.opportunity_ranking -- the Opportunity Ranking Engine
(Milestone 45, ADR-0047). **Extends** the existing `research`
schema/role (Milestone 3 onward) -- a second subpackage alongside its
own sibling `edge_lifecycle` (Milestone 44) -- no new bounded context.
See the top-level `aurum_core.research` README for full status.

**This subpackage evaluates every active research edge and produces
deterministic rankings** based on research quality, statistical
strength, health, and current market context. It prioritizes
opportunities. It does not discover new edges, does not execute trades,
does not allocate capital, and does not generate buy/sell signals. No
ML, no AI, no Bayesian ranking, no reinforcement learning, no
optimisation algorithms anywhere in this module.

Deliberately separate from `aurum_core.pipeline.ranking` (Milestone 5)
-- also self-titled "Opportunity Ranking Engine," but a live,
single-cycle, explicitly-unweighted decision function over trade
setups, never persisted. Neither module imports the other. See
ADR-0047 Context for the full disclosure.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.research.opportunity_ranking.evaluation import evaluate_opportunity
from aurum_core.research.opportunity_ranking.events import (
    OpportunityArchived,
    OpportunityCreated,
    OpportunityEvaluated,
    OpportunityRanked,
    OpportunitySuperseded,
)
from aurum_core.research.opportunity_ranking.lifecycle import (
    ALL_OPPORTUNITY_EVENT_KINDS,
    ALL_OPPORTUNITY_STATUSES,
    OpportunityEventKind,
    OpportunityRankingError,
    OpportunityStatus,
    is_valid_opportunity_status,
)
from aurum_core.research.opportunity_ranking.monitoring import (
    ScoreDistribution,
    compute_average_score,
    compute_confidence_distribution,
    compute_opportunity_status_distribution,
    compute_ranking_stability,
    compute_regime_distribution,
    list_highest_ranked_opportunities,
    list_largest_score_changes,
    list_lowest_ranked_opportunities,
)
from aurum_core.research.opportunity_ranking.opportunities import register_opportunity
from aurum_core.research.opportunity_ranking.ranking_pass import (
    archive_opportunity,
    rank_opportunities,
)
from aurum_core.research.opportunity_ranking.repository import (
    DuplicateOpportunityError,
    DuplicateOpportunityRankingError,
    DuplicateOpportunityRankingHistoryError,
    DuplicateOpportunityScoreError,
    Opportunity,
    OpportunityLifecycleEvent,
    OpportunityRanking,
    OpportunityRankingHistory,
    OpportunityScore,
    assemble_opportunity,
    assemble_opportunity_ranking,
    assemble_opportunity_ranking_history,
    assemble_opportunity_score,
    get_current_opportunity_for_edge,
    get_current_ranking_for_opportunity,
    get_latest_ranking_for_opportunity,
    get_opportunity_ranking_history_row,
    get_opportunity_ranking_row,
    get_opportunity_row,
    get_opportunity_score_for_opportunity,
    get_opportunity_score_row,
    list_all_opportunities,
    list_current_rankings,
    list_opportunities_by_confidence,
    list_opportunities_by_edge,
    list_opportunities_by_regime,
    list_opportunities_by_status,
    list_opportunity_lifecycle_events,
    list_opportunity_ranking_history,
    list_ranking_snapshots,
)
from aurum_core.research.opportunity_ranking.scoring import (
    KNOWN_RANKING_INPUTS,
    OpportunityRankingParameters,
    compute_age_in_days,
    compute_evidence_count_score,
    compute_historical_persistence_score,
    compute_overall_score,
    compute_regime_compatibility_score,
    compute_validation_frequency_score,
)

__all__ = [
    "ALL_OPPORTUNITY_EVENT_KINDS",
    "ALL_OPPORTUNITY_STATUSES",
    "KNOWN_RANKING_INPUTS",
    "DuplicateOpportunityError",
    "DuplicateOpportunityRankingError",
    "DuplicateOpportunityRankingHistoryError",
    "DuplicateOpportunityScoreError",
    "Opportunity",
    "OpportunityArchived",
    "OpportunityCreated",
    "OpportunityEvaluated",
    "OpportunityEventKind",
    "OpportunityLifecycleEvent",
    "OpportunityRanked",
    "OpportunityRanking",
    "OpportunityRankingError",
    "OpportunityRankingHistory",
    "OpportunityRankingParameters",
    "OpportunityScore",
    "OpportunityStatus",
    "OpportunitySuperseded",
    "ScoreDistribution",
    "archive_opportunity",
    "assemble_opportunity",
    "assemble_opportunity_ranking",
    "assemble_opportunity_ranking_history",
    "assemble_opportunity_score",
    "compute_age_in_days",
    "compute_average_score",
    "compute_confidence_distribution",
    "compute_evidence_count_score",
    "compute_historical_persistence_score",
    "compute_opportunity_status_distribution",
    "compute_overall_score",
    "compute_ranking_stability",
    "compute_regime_compatibility_score",
    "compute_regime_distribution",
    "compute_validation_frequency_score",
    "evaluate_opportunity",
    "get_current_opportunity_for_edge",
    "get_current_ranking_for_opportunity",
    "get_latest_ranking_for_opportunity",
    "get_opportunity_ranking_history_row",
    "get_opportunity_ranking_row",
    "get_opportunity_row",
    "get_opportunity_score_for_opportunity",
    "get_opportunity_score_row",
    "is_valid_opportunity_status",
    "list_all_opportunities",
    "list_current_rankings",
    "list_highest_ranked_opportunities",
    "list_largest_score_changes",
    "list_lowest_ranked_opportunities",
    "list_opportunities_by_confidence",
    "list_opportunities_by_edge",
    "list_opportunities_by_regime",
    "list_opportunities_by_status",
    "list_opportunity_lifecycle_events",
    "list_opportunity_ranking_history",
    "list_ranking_snapshots",
    "rank_opportunities",
    "register_opportunity",
]
