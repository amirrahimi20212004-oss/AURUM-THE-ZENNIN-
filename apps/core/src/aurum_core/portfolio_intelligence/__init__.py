"""portfolio_intelligence -- the Portfolio Intelligence foundation
(Milestone 37, ADR-0039). Owns schema `portfolio_intelligence`. See
README.md for full status.

**This module manages multiple, independently named `Portfolio`
entities, their positions, and reviewable recommendation records.** It
performs no portfolio optimisation, no mean-variance optimisation, no
Kelly Criterion, no risk calculations, no statistical analysis, no AI,
no trading execution. It imports nothing beyond `common`.

Deliberately separate from `aurum_core.portfolio` (Milestone 24), which
manages one implicit, whole-of-platform research portfolio with real
computed allocation/budgeting/exposure/correlation/concentration/
health/stress/performance analytics -- see ADR-0039 Context.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.portfolio_intelligence.classification import (
    KNOWN_REFERENCE_KINDS,
    POSITION_DIRECTIONS,
    is_valid_position_direction,
)
from aurum_core.portfolio_intelligence.events import (
    PortfolioActivated,
    PortfolioArchived,
    PortfolioCreated,
    PositionAdded,
    PositionRemoved,
    RecommendationAccepted,
    RecommendationGenerated,
    RecommendationRejected,
    RecommendationReviewed,
)
from aurum_core.portfolio_intelligence.lifecycle import (
    ALL_EVENT_KINDS,
    ALL_PORTFOLIO_STATUSES,
    ALL_POSITION_STATUSES,
    ALL_RECOMMENDATION_STATUSES,
    EventKind,
    LifecycleError,
    PortfolioStatus,
    PositionStatus,
    RecommendationStatus,
    is_valid_portfolio_status,
    is_valid_position_status,
    is_valid_recommendation_status,
)
from aurum_core.portfolio_intelligence.monitoring import (
    MonitoringSnapshot,
    accept_recommendation,
    activate_portfolio,
    archive_portfolio,
    reject_recommendation,
    review_recommendation,
    summarize_monitoring,
)
from aurum_core.portfolio_intelligence.portfolios import create_portfolio
from aurum_core.portfolio_intelligence.positions import add_position, remove_position
from aurum_core.portfolio_intelligence.recommendations import generate_recommendation
from aurum_core.portfolio_intelligence.repository import (
    DuplicatePortfolioError,
    DuplicatePositionError,
    DuplicateRecommendationError,
    Portfolio,
    PortfolioPosition,
    PortfolioRecommendation,
    assemble_portfolio,
    assemble_position,
    assemble_recommendation,
    get_portfolio_row,
    get_position_row,
    get_recommendation_row,
    list_active_portfolios,
    list_archived_portfolios,
    list_by_status,
    list_outstanding_reviews,
    list_portfolios,
    list_positions_by_portfolio,
    list_recommendations_by_alpha_candidate,
    list_recommendations_by_portfolio,
    list_recommendations_by_status,
    list_recommendations_by_strategy,
)

__all__ = [
    "ALL_EVENT_KINDS",
    "ALL_PORTFOLIO_STATUSES",
    "ALL_POSITION_STATUSES",
    "ALL_RECOMMENDATION_STATUSES",
    "KNOWN_REFERENCE_KINDS",
    "POSITION_DIRECTIONS",
    "DuplicatePortfolioError",
    "DuplicatePositionError",
    "DuplicateRecommendationError",
    "EventKind",
    "LifecycleError",
    "MonitoringSnapshot",
    "Portfolio",
    "PortfolioActivated",
    "PortfolioArchived",
    "PortfolioCreated",
    "PortfolioPosition",
    "PortfolioRecommendation",
    "PortfolioStatus",
    "PositionAdded",
    "PositionRemoved",
    "PositionStatus",
    "RecommendationAccepted",
    "RecommendationGenerated",
    "RecommendationRejected",
    "RecommendationReviewed",
    "RecommendationStatus",
    "accept_recommendation",
    "activate_portfolio",
    "add_position",
    "archive_portfolio",
    "assemble_portfolio",
    "assemble_position",
    "assemble_recommendation",
    "create_portfolio",
    "generate_recommendation",
    "get_portfolio_row",
    "get_position_row",
    "get_recommendation_row",
    "is_valid_portfolio_status",
    "is_valid_position_direction",
    "is_valid_position_status",
    "is_valid_recommendation_status",
    "list_active_portfolios",
    "list_archived_portfolios",
    "list_by_status",
    "list_outstanding_reviews",
    "list_portfolios",
    "list_positions_by_portfolio",
    "list_recommendations_by_alpha_candidate",
    "list_recommendations_by_portfolio",
    "list_recommendations_by_status",
    "list_recommendations_by_strategy",
    "reject_recommendation",
    "remove_position",
    "review_recommendation",
    "summarize_monitoring",
]
