"""Feature `(feature_id, version)` pin consistency (claim D4).

Milestone 73 bumped `ema_close_1h` `v1` -> `v2` and, per
`intelligence.engine.FEATURE_VECTOR_SCHEMA_VERSION`'s own documented
rule ("a feature version bump ... is a new vector schema version"),
`fv-v3` -> `fv-v4`. Two consumers pin that pair by hand:
`intelligence.regime._REQUIRED_FEATURES` and
`strategies.trend_pullback.strategy._REQUIRED_EMA_FEATURE`.

**Why this file exists.** A missed pin fails *silently and far from its
cause*: the regime engine simply stops resolving the feature and returns
`uncertain`, and the strategy returns `NoTrade(C-06, EMA_UNAVAILABLE)` —
which is the exact symptom the bump was made to fix. The Milestone 73
bump surfaced as 33 failures in unrelated-looking regime tests before
the cause was found. These assertions turn that into one loud, local
failure naming the file to edit.

Pure — no database, no corpus, no fixture data. Private consumer
constants are imported deliberately: the pins are the thing under test,
and a public re-export would only add an indirection that could itself
drift.
"""

from aurum_core.intelligence.engine import (
    CURRENT_FEATURE_VERSIONS,
    FEATURE_IDS_IN_CANONICAL_ORDER,
    FEATURE_VECTOR_SCHEMA_VERSION,
)
from aurum_core.intelligence.regime import _REQUIRED_FEATURES
from aurum_core.strategies.trend_pullback.strategy import (
    _REQUIRED_ATR_FEATURE,
    _REQUIRED_EMA_FEATURE,
)

_ENGINE = "aurum_core/intelligence/engine.py"
_REGIME = "aurum_core/intelligence/regime.py"
_STRATEGY = "aurum_core/strategies/trend_pullback/strategy.py"


def test_regime_required_features_match_the_engine_registry() -> None:
    """Every `(feature_id, version)` the regime engine requires must be
    the version the Feature Engine actually publishes.

    This is the drift-proof assertion: it compares two independent
    declarations rather than either against a literal, so it keeps
    working across future bumps without being edited.
    """
    for feature_id, pinned in _REQUIRED_FEATURES:
        current = CURRENT_FEATURE_VERSIONS.get(feature_id)
        assert current is not None, (
            f"{_REGIME} pins {feature_id!r}, which {_ENGINE} does not publish "
            f"at all. Published features: {sorted(CURRENT_FEATURE_VERSIONS)}"
        )
        assert pinned == current, (
            f"VERSION PIN DRIFT: {_REGIME} pins {feature_id!r} at {pinned!r} "
            f"but {_ENGINE} publishes {current!r}. The regime engine will "
            f"silently fail to resolve this feature and return 'uncertain'. "
            f"Update _REQUIRED_FEATURES in {_REGIME}."
        )


def test_trend_pullback_required_features_match_the_engine_registry() -> None:
    """Same check for the strategy's own two pins. A drifted pin here
    yields `NoTrade(C-06, EMA_UNAVAILABLE)` at every evaluation."""
    for feature_id, pinned in (_REQUIRED_ATR_FEATURE, _REQUIRED_EMA_FEATURE):
        current = CURRENT_FEATURE_VERSIONS.get(feature_id)
        assert (
            current is not None
        ), f"{_STRATEGY} pins {feature_id!r}, which {_ENGINE} does not publish."
        assert pinned == current, (
            f"VERSION PIN DRIFT: {_STRATEGY} pins {feature_id!r} at {pinned!r} "
            f"but {_ENGINE} publishes {current!r}. TrendPullbackStrategy will "
            f"return NoTrade(C-06, EMA_UNAVAILABLE) at every evaluation. "
            f"Update _REQUIRED_ATR_FEATURE/_REQUIRED_EMA_FEATURE in {_STRATEGY}."
        )


def test_ema_close_1h_is_pinned_at_v2() -> None:
    """Literal anchor for the Milestone 73 bump.

    The consistency tests above would still pass if every declaration
    were reverted together; this one catches that, because reverting
    `ema_close_1h` to `v1` reinstates the 600-clock-hour warm-up defect
    that made the feature permanently WARMUP for non-24/7 instruments.
    """
    assert CURRENT_FEATURE_VERSIONS["ema_close_1h"] == "v2", (
        f"ema_close_1h is pinned at "
        f"{CURRENT_FEATURE_VERSIONS['ema_close_1h']!r}, expected 'v2'. "
        f"v2 is the count-based 1h retrieval introduced in Milestone 73; "
        f"reverting it restores a permanently-unreachable warm-up."
    )


def test_vector_schema_version_is_fv_v4() -> None:
    """Literal anchor for the schema bump the feature bump forced.

    `FEATURE_VECTOR_SCHEMA_VERSION`'s own docstring makes a feature
    version bump a new vector schema version. If `ema_close_1h` moves
    again without this constant moving, persisted vectors become
    non-comparable across a silent semantic change.
    """
    assert FEATURE_VECTOR_SCHEMA_VERSION == "fv-v4", (
        f"FEATURE_VECTOR_SCHEMA_VERSION is {FEATURE_VECTOR_SCHEMA_VERSION!r}, "
        f"expected 'fv-v4'. Per its own docstring in {_ENGINE}, any feature "
        f"version bump requires a new vector schema version — bump this "
        f"constant and record the reason in its docstring."
    )


def test_every_published_feature_appears_in_the_canonical_order() -> None:
    """`CURRENT_FEATURE_VERSIONS` and `FEATURE_IDS_IN_CANONICAL_ORDER` are
    both derived from `_FEATURE_SPECS`, so they must agree. Guards against
    a future refactor deriving one of them differently."""
    assert set(CURRENT_FEATURE_VERSIONS) == set(FEATURE_IDS_IN_CANONICAL_ORDER), (
        f"CURRENT_FEATURE_VERSIONS and FEATURE_IDS_IN_CANONICAL_ORDER "
        f"disagree in {_ENGINE}. Symmetric difference: "
        f"{set(CURRENT_FEATURE_VERSIONS) ^ set(FEATURE_IDS_IN_CANONICAL_ORDER)}"
    )
