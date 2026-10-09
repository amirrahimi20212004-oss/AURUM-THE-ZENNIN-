"""intelligence — versioned feature engine (DOC-18) and regime engine
(DOC-17, configured by DOC-10); schema `intelligence` (docs/03 §3). See
README.md for the full milestone-by-milestone status: foundational
descriptive features are implemented and operational; the regime
classifier is now real and active (Milestone 9) — `RegimeEngine.classify`
evaluates a deterministic, priority-ordered condition set (DOC-10 §5)
rather than always returning `"uncertain"`, though every threshold
remains a research default, not a DOC-17 §12-validated one (B-06
further resolved, not closed).

Public interface — import from here, not the submodules directly.
"""

from aurum_core.intelligence.engine import (
    ATR_PERIOD_PARAMETER_ID,
    ATR_PERIOD_PARAMETER_VERSION,
    CURRENT_FEATURE_ENGINE_VERSION,
    CURRENT_FEATURE_VERSIONS,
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
    CalendarStatus,
    EventSeverity,
    NewsContext,
    NewsEvent,
    evaluate_news_context,
)
from aurum_core.intelligence.regime import (
    CURRENT_REGIME_CONFIG_VERSION,
    CURRENT_REGIME_ENGINE_VERSION,
    CURRENT_TAXONOMY_VERSION,
    RegimeEngine,
    get_latest_regime_record,
    get_regime_record_by_ref,
    list_regime_records,
    persist_regime_record,
)
from aurum_core.intelligence.sessions import (
    ASIAN_SESSION,
    DAILY_CANDLE_BOUNDARY_LOCAL_TIME,
    LONDON_SESSION,
    LONDON_TZ,
    NEW_YORK_SESSION,
    NEW_YORK_TZ,
    MajorSessionKind,
    SessionId,
    asian_session_window_utc,
    classify_session,
    daily_candle_boundary_utc,
    is_weekend_closure,
    london_session_window_utc,
    new_york_session_window_utc,
    opening_drive_active_session_utc,
    overlap_window_utc,
    week_open_utc,
)
from aurum_core.intelligence.snapshots import create_feature_regime_snapshot

__all__ = [
    "ASIAN_SESSION",
    "ATR_PERIOD_PARAMETER_ID",
    "ATR_PERIOD_PARAMETER_VERSION",
    "CURRENT_FEATURE_ENGINE_VERSION",
    "CURRENT_FEATURE_VERSIONS",
    "CURRENT_REGIME_CONFIG_VERSION",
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
    "CalendarStatus",
    "EventSeverity",
    "FeatureEngine",
    "FeatureRegistrationError",
    "FeatureView",
    "MajorSessionKind",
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
    "get_regime_record_by_ref",
    "is_weekend_closure",
    "list_feature_definitions",
    "list_regime_records",
    "london_session_window_utc",
    "new_york_session_window_utc",
    "opening_drive_active_session_utc",
    "overlap_window_utc",
    "persist_regime_record",
    "register_feature",
    "week_open_utc",
]
