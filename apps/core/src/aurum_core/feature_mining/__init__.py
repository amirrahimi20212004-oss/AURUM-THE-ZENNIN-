"""feature_mining — the Deterministic Feature Mining Engine (Milestone
21). Computes reproducible quantitative features from caller-supplied
market bars for the Research Discovery Framework (`aurum_core.
discovery`, Milestone 20) to evaluate. Owns no schema, no table, no
migration — a pure, in-memory computation and registry layer, exactly
like `probability`/`execution_analysis`'s own schema-less precedent.

**This is not a strategy engine. It generates no trade signal, ranks no
strategy, executes nothing, and optimises no parameter.** No AI, no
machine learning, no broker dependency, no strategy dependency — the
only import this package makes beyond the Python standard library is
`aurum_core.common` (for UTC timestamp validation).

**Deliberately independent of `intelligence.features`/`docs/18`'s own
live Feature Engine.** `docs/18` §1 states that engine is "the only
authoritative source of engineered market features" for the live/
strategy-facing surface — this module is the "quarantined
`research`-namespace" feature-computation surface `docs/18` §14 itself
names as a valid future extension: never resolvable via `MarketView`,
never live-bound, never a strategy input. Every feature here is
independently, disclosed-ly reimplemented (never imported) even where
the name overlaps (`ATR`, `True Range`) — the same "independently
reimplemented, never imported" precedent `paper.metrics`/`shadow.
metrics`/`edge.metrics`/`discovery.metrics` already established for
their own domains. See `docs/35` for the full architecture.

Public interface — import from here, not the submodules directly
(the eight category modules — `volatility`, `momentum`, `statistics`,
`volume`, `liquidity`, `structure`, `temporal`, `entropy`, `information`
— are imported below purely for their module-level self-registration
side effect; importing this package is what populates the process-wide
registry).
"""

from aurum_core.feature_mining import (  # noqa: F401
    entropy,
    information,
    liquidity,
    momentum,
    statistics,
    structure,
    temporal,
    volatility,
    volume,
)
from aurum_core.feature_mining.cache import FeatureCache, FeatureCacheKey
from aurum_core.feature_mining.categories import (
    ALL_FEATURE_CATEGORIES,
    RESERVED_CATEGORIES,
    FeatureCategory,
    is_valid_feature_category,
)
from aurum_core.feature_mining.engine import (
    compute_feature,
    compute_feature_result_fingerprint,
    compute_feature_set,
)
from aurum_core.feature_mining.exceptions import (
    DuplicateFeatureError,
    FeatureMiningError,
    FeatureValidationError,
    InvalidFeatureVersionError,
    LookAheadViolationError,
    UnknownFeatureError,
)
from aurum_core.feature_mining.feature import (
    ALL_FEATURE_STATUSES,
    ALL_REQUIRED_INPUTS,
    FeatureComputationContext,
    FeatureError,
    FeatureResult,
    FeatureStatus,
    MarketBar,
    RawFeatureOutcome,
    RequiredInput,
)
from aurum_core.feature_mining.metadata import (
    FeatureMetadata,
    MetadataError,
    build_feature_metadata,
    compute_feature_definition_fingerprint,
)
from aurum_core.feature_mining.quality import (
    ALL_QUALITY_STATES,
    FeatureQuality,
    QualityState,
    compute_feature_quality,
)
from aurum_core.feature_mining.registry import (
    Feature,
    FeatureRegistry,
    get_registry,
    is_valid_feature_version,
    register_feature,
)
from aurum_core.feature_mining.validation import (
    PreflightResult,
    run_preflight,
    validate_output_range,
    verify_reproducibility,
)

__all__ = [
    "ALL_FEATURE_CATEGORIES",
    "ALL_FEATURE_STATUSES",
    "ALL_QUALITY_STATES",
    "ALL_REQUIRED_INPUTS",
    "RESERVED_CATEGORIES",
    "DuplicateFeatureError",
    "Feature",
    "FeatureCache",
    "FeatureCacheKey",
    "FeatureCategory",
    "FeatureComputationContext",
    "FeatureError",
    "FeatureMetadata",
    "FeatureMiningError",
    "FeatureQuality",
    "FeatureRegistry",
    "FeatureResult",
    "FeatureStatus",
    "FeatureValidationError",
    "InvalidFeatureVersionError",
    "LookAheadViolationError",
    "MarketBar",
    "MetadataError",
    "PreflightResult",
    "QualityState",
    "RawFeatureOutcome",
    "RequiredInput",
    "UnknownFeatureError",
    "build_feature_metadata",
    "compute_feature",
    "compute_feature_definition_fingerprint",
    "compute_feature_quality",
    "compute_feature_result_fingerprint",
    "compute_feature_set",
    "get_registry",
    "is_valid_feature_category",
    "is_valid_feature_version",
    "register_feature",
    "run_preflight",
    "validate_output_range",
    "verify_reproducibility",
]
