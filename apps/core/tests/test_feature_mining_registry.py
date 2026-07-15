"""`feature_mining.registry` tests. Pure functions -- no database
required.
"""

import pytest

from aurum_core.feature_mining.exceptions import (
    DuplicateFeatureError,
    InvalidFeatureVersionError,
    UnknownFeatureError,
)
from aurum_core.feature_mining.metadata import build_feature_metadata
from aurum_core.feature_mining.registry import (
    Feature,
    FeatureRegistry,
    get_registry,
    is_valid_feature_version,
)


def _feature(feature_id: str = "FM-TEST-001", version: str = "v1") -> Feature:
    return Feature(
        metadata=build_feature_metadata(
            feature_id=feature_id,
            version=version,
            category="volatility",
            description="test feature",
            warmup_length=1,
            required_inputs=(),
        ),
        compute=lambda ctx: (None, "OK", ()),
    )


def test_is_valid_feature_version() -> None:
    assert is_valid_feature_version("v1")
    assert is_valid_feature_version("v42")
    assert not is_valid_feature_version("1.0.0")
    assert not is_valid_feature_version("v0")
    assert not is_valid_feature_version("latest")


def test_register_rejects_invalid_version_format() -> None:
    registry = FeatureRegistry()
    with pytest.raises(InvalidFeatureVersionError):
        registry.register(_feature(version="latest"))


def test_register_prevents_duplicate_feature_id_and_version() -> None:
    registry = FeatureRegistry()
    registry.register(_feature())
    with pytest.raises(DuplicateFeatureError):
        registry.register(_feature())


def test_register_allows_a_new_version_of_an_existing_feature_id() -> None:
    registry = FeatureRegistry()
    registry.register(_feature(version="v1"))
    registry.register(_feature(version="v2"))
    assert len(registry) == 2


def test_get_requires_exact_version_pin() -> None:
    registry = FeatureRegistry()
    registry.register(_feature())
    feature = registry.get("FM-TEST-001", "v1")
    assert feature.metadata.feature_id == "FM-TEST-001"


def test_get_raises_on_unknown_feature() -> None:
    registry = FeatureRegistry()
    with pytest.raises(UnknownFeatureError):
        registry.get("FM-UNKNOWN-001", "v1")


def test_get_latest_version_never_used_for_binding_but_available_for_discovery() -> (
    None
):
    registry = FeatureRegistry()
    registry.register(_feature(version="v1"))
    registry.register(_feature(version="v2"))
    assert registry.get_latest_version("FM-TEST-001") == "v2"


def test_get_latest_version_raises_on_unknown_feature() -> None:
    registry = FeatureRegistry()
    with pytest.raises(UnknownFeatureError):
        registry.get_latest_version("FM-UNKNOWN-001")


def test_list_feature_ids() -> None:
    registry = FeatureRegistry()
    registry.register(_feature(feature_id="FM-A-001"))
    registry.register(_feature(feature_id="FM-B-001"))
    assert registry.list_feature_ids() == ("FM-A-001", "FM-B-001")


def test_list_features_filters_by_category() -> None:
    registry = FeatureRegistry()
    registry.register(_feature(feature_id="FM-A-001"))
    features = registry.list_features(category="volatility")
    assert len(features) == 1
    assert registry.list_features(category="momentum") == ()


def test_list_features_rejects_unknown_category() -> None:
    registry = FeatureRegistry()
    with pytest.raises(ValueError, match="category"):
        registry.list_features(category="astrology")  # type: ignore[arg-type]


# --- The real, process-wide singleton -----------------------------------------------


def test_shared_registry_has_thirty_v1_features() -> None:
    import aurum_core.feature_mining  # noqa: F401  (ensures every category module is imported)

    registry = get_registry()
    assert len(registry.list_feature_ids()) == 30
    assert len(registry) == 30


def test_shared_registry_covers_every_non_reserved_category() -> None:
    import aurum_core.feature_mining  # noqa: F401

    registry = get_registry()
    for category in (
        "volatility",
        "momentum",
        "statistical",
        "volume",
        "liquidity",
        "market_structure",
        "temporal",
        "entropy",
        "information_theory",
    ):
        assert len(registry.list_features(category=category)) > 0, category
    for category in ("trend", "cross_instrument", "regime_dependent"):
        assert registry.list_features(category=category) == ()  # type: ignore[arg-type]
