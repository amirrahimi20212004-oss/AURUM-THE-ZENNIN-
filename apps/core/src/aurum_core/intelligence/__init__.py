"""intelligence — versioned feature engine (DOC-18) and regime research
infrastructure (DOC-17); schema `intelligence` (docs/03 §3). See
README.md for Milestone 3 scope: foundational descriptive features are
implemented and operational; the regime classifier is infrastructure
only (`RegimeEngine.classify` always returns `"uncertain"` — B-06 open).

Public interface — import from here, not the submodules directly.
"""

from aurum_core.intelligence.engine import (
    ATR_PERIOD_PARAMETER_ID,
    ATR_PERIOD_PARAMETER_VERSION,
    CURRENT_FEATURE_ENGINE_VERSION,
    DEFAULT_ATR_PERIOD,
    DEFAULT_EMA_PERIOD,
    DEFAULT_ROLLING_LOOKBACK,
    EMA_BURN_IN_MULTIPLE,
    EMA_PERIOD_PARAMETER_ID,
    EMA_PERIOD_PARAMETER_VERSION,
    FEATURE_IDS_IN_CANONICAL_ORDER,
    FEATURE_VECTOR_SCHEMA_VERSION,
    ROLLING_LOOKBACK_PARAMETER_ID,
    ROLLING_LOOKBACK_PARAMETER_VERSION,
    FeatureEngine,
    bootstrap_feature_registry,
)
from aurum_core.intelligence.feature_registry import (
    FeatureRegistrationError,
    get_feature_definition,
    list_feature_definitions,
    register_feature,
)
from aurum_core.intelligence.feature_view import (
    FeatureView,
    ServedFeatureValue,
    build_feature_view,
)
from aurum_core.intelligence.identity import (
    compute_classification_ref,
    compute_feature_vector_ref,
)
from aurum_core.intelligence.news import (
    EMPTY_CALENDAR,
    EventSeverity,
    NewsContext,
    NewsEvent,
    evaluate_news_context,
)
from aurum_core.intelligence.regime import (
    CURRENT_REGIME_ENGINE_VERSION,
    CURRENT_TAXONOMY_VERSION,
    UNCONFIGURED_REGIME_CONFIG_VERSION,
    RegimeEngine,
    get_latest_regime_record,
    persist_regime_record,
)
from aurum_core.intelligence.sessions import (
    ASIAN_SESSION,
    DAILY_CANDLE_BOUNDARY_LOCAL_TIME,
    LONDON_SESSION,
    LONDON_TZ,
    NEW_YORK_SESSION,
    NEW_YORK_TZ,
    SessionId,
    asian_session_window_utc,
    classify_session,
    daily_candle_boundary_utc,
    is_weekend_closure,
    london_session_window_utc,
    new_york_session_window_utc,
    overlap_window_utc,
    week_open_utc,
)
from aurum_core.intelligence.snapshots import create_feature_regime_snapshot

__all__ = [
    "ASIAN_SESSION",
    "ATR_PERIOD_PARAMETER_ID",
    "ATR_PERIOD_PARAMETER_VERSION",
    "CURRENT_FEATURE_ENGINE_VERSION",
    "CURRENT_REGIME_ENGINE_VERSION",
    "CURRENT_TAXONOMY_VERSION",
    "DAILY_CANDLE_BOUNDARY_LOCAL_TIME",
    "DEFAULT_ATR_PERIOD",
    "DEFAULT_EMA_PERIOD",
    "DEFAULT_ROLLING_LOOKBACK",
    "EMA_BURN_IN_MULTIPLE",
    "EMA_PERIOD_PARAMETER_ID",
    "EMA_PERIOD_PARAMETER_VERSION",
    "EMPTY_CALENDAR",
    "FEATURE_IDS_IN_CANONICAL_ORDER",
    "FEATURE_VECTOR_SCHEMA_VERSION",
    "LONDON_SESSION",
    "LONDON_TZ",
    "NEW_YORK_SESSION",
    "NEW_YORK_TZ",
    "ROLLING_LOOKBACK_PARAMETER_ID",
    "ROLLING_LOOKBACK_PARAMETER_VERSION",
    "UNCONFIGURED_REGIME_CONFIG_VERSION",
    "EventSeverity",
    "FeatureEngine",
    "FeatureRegistrationError",
    "FeatureView",
    "NewsContext",
    "NewsEvent",
    "RegimeEngine",
    "ServedFeatureValue",
    "SessionId",
    "asian_session_window_utc",
    "bootstrap_feature_registry",
    "build_feature_view",
    "classify_session",
    "compute_classification_ref",
    "compute_feature_vector_ref",
    "create_feature_regime_snapshot",
    "daily_candle_boundary_utc",
    "evaluate_news_context",
    "get_feature_definition",
    "get_latest_regime_record",
    "is_weekend_closure",
    "list_feature_definitions",
    "london_session_window_utc",
    "new_york_session_window_utc",
    "overlap_window_utc",
    "persist_regime_record",
    "register_feature",
    "week_open_utc",
]
