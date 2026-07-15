"""Exception hierarchy for the Feature Mining Engine (Milestone 21).
Every failure this package raises is one of these, never a bare
`ValueError`/`KeyError` — a caller can always catch `FeatureMiningError`
and know it came from this module."""


class FeatureMiningError(Exception):
    """Base class for every exception this package raises."""


class DuplicateFeatureError(FeatureMiningError):
    """A registration attempted to overwrite an already-registered
    `(feature_id, version)` pair. The registry never permits this —
    "accidental overwrite" is structurally impossible, not merely
    discouraged (mirrors P-06's insert-only discipline, applied here to
    an in-memory registry rather than a database row)."""


class UnknownFeatureError(FeatureMiningError):
    """A caller requested a `(feature_id, version)` pair, or a bare
    `feature_id`, that the registry has never seen."""


class InvalidFeatureVersionError(FeatureMiningError):
    """A registration used a version string that does not match this
    module's version format (`vN`, §`registry.py`)."""


class FeatureValidationError(FeatureMiningError):
    """A `FeatureComputationContext` failed a structural precondition
    that must halt computation entirely, rather than degrade to a
    non-`OK` `FeatureStatus` (currently unused by the engine itself,
    which prefers returning a status-bearing `FeatureResult` over
    raising — reserved for callers who explicitly want fail-fast
    behaviour instead)."""


class LookAheadViolationError(FeatureMiningError):
    """A bar in the supplied context carries a timestamp strictly after
    `evaluation_time`, or bars are not in strictly increasing
    chronological order — a look-ahead breach (P-02). The engine itself
    converts this into a `LOOKAHEAD_VIOLATION` status rather than
    raising (mirrors docs/18 §7's own "hard failure of the evaluation
    cycle" read as a status, not an exception, at this module's own
    scale); this exception exists for callers who want to fail fast
    instead of inspecting a status."""
