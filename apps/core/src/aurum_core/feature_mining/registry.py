"""The Feature Registry (Milestone 21 task brief "Feature Registry") —
the versioned catalogue of every feature this module can compute.
Mirrors `discovery.lifecycle`/`challenger.champions`'s own "in-code,
structurally-enforced" discipline, but entirely in-memory: this module
owns no schema, no table, no migration (the task's own fixed file list
names no `db.py`/`models.py`) — a feature's identity and definition live
only as long as the process that registered it, exactly like
`intelligence`'s own registry is *data*, except here the data is Python
objects, not database rows, since nothing needs to survive a process
restart (every v1 feature self-registers at import time, deterministically,
every time).

**Version pinning is structural**: `get` requires an explicit `version`
argument — there is no "get me the latest" path used anywhere in this
module's own computation flow, mirroring `docs/18` §6's "consumers bind
to `(feature_id, version)` explicitly — never 'latest' in anything that
records a decision." `get_latest_version` exists only for discovery/
browsing callers, never for binding.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from aurum_core.feature_mining.categories import ALL_FEATURE_CATEGORIES, FeatureCategory
from aurum_core.feature_mining.exceptions import (
    DuplicateFeatureError,
    InvalidFeatureVersionError,
    UnknownFeatureError,
)
from aurum_core.feature_mining.feature import (
    FeatureComputationContext,
    RawFeatureOutcome,
)
from aurum_core.feature_mining.metadata import FeatureMetadata

_VERSION_PATTERN = re.compile(r"^v[1-9][0-9]*$")
"""`v1`, `v2`, ... — mirrors `research.walkforward.
WALK_FORWARD_SCHEME_VERSION`'s own `"v1-rolling"` string-versioning
convention loosely; a plain, disclosed v1 simplification rather than a
full semver parser, since every feature in this milestone's initial
library is exactly `v1`."""


def is_valid_feature_version(version: str) -> bool:
    return bool(_VERSION_PATTERN.match(version))


@dataclass(frozen=True, slots=True, kw_only=True)
class Feature:
    """A registered feature: its metadata plus the pure function that
    computes it. `compute` assumes the caller (`engine.py`) has already
    run every preflight check in `validation.py` — it is written for the
    common case and returns `(value, status, reasons)` (`RawFeatureOutcome`,
    `feature.py`), never a full `FeatureResult` itself."""

    metadata: FeatureMetadata
    compute: Callable[[FeatureComputationContext], RawFeatureOutcome]


class FeatureRegistry:
    """A fresh, empty registry — tests construct their own instance to
    exercise duplicate/lookup/discovery behaviour in isolation; the
    module-level singleton (`get_registry()`) is what every v1 feature
    module actually registers into at import time."""

    def __init__(self) -> None:
        self._features: dict[tuple[str, str], Feature] = {}

    def register(self, feature: Feature) -> None:
        """Refuses silently overwriting an already-registered
        `(feature_id, version)` pair — "prevents accidental overwrite"
        (task brief), enforced here, not merely documented."""
        if not is_valid_feature_version(feature.metadata.version):
            raise InvalidFeatureVersionError(
                f"version must match {_VERSION_PATTERN.pattern!r}, "
                f"got {feature.metadata.version!r}"
            )
        key = (feature.metadata.feature_id, feature.metadata.version)
        if key in self._features:
            raise DuplicateFeatureError(
                f"feature {feature.metadata.feature_id!r} version "
                f"{feature.metadata.version!r} is already registered — a genuinely "
                "different feature must use a new feature_id or version, never "
                "overwrite this one"
            )
        self._features[key] = feature

    def get(self, feature_id: str, version: str) -> Feature:
        key = (feature_id, version)
        if key not in self._features:
            raise UnknownFeatureError(
                f"no feature {feature_id!r} version {version!r} is registered"
            )
        return self._features[key]

    def get_latest_version(self, feature_id: str) -> str:
        """For discovery/browsing only — never used to bind a
        computation (see module docstring)."""
        versions = sorted(
            (v for (fid, v) in self._features if fid == feature_id),
            key=lambda v: int(v[1:]),
        )
        if not versions:
            raise UnknownFeatureError(f"no feature {feature_id!r} is registered")
        return versions[-1]

    def list_feature_ids(self) -> tuple[str, ...]:
        return tuple(sorted({fid for (fid, _v) in self._features}))

    def list_features(
        self, *, category: FeatureCategory | None = None
    ) -> tuple[Feature, ...]:
        if category is not None and category not in ALL_FEATURE_CATEGORIES:
            raise ValueError(
                f"category must be one of {sorted(ALL_FEATURE_CATEGORIES)}, "
                f"got {category!r}"
            )
        features: Iterable[Feature] = self._features.values()
        if category is not None:
            features = (f for f in features if f.metadata.category == category)
        return tuple(
            sorted(features, key=lambda f: (f.metadata.feature_id, f.metadata.version))
        )

    def __len__(self) -> int:
        return len(self._features)


_REGISTRY = FeatureRegistry()


def get_registry() -> FeatureRegistry:
    """The single, process-wide registry every v1 feature module
    (`volatility.py`, `momentum.py`, ...) registers into at import time,
    and that `engine.py` resolves against by default."""
    return _REGISTRY


def register_feature(feature: Feature) -> None:
    """Convenience wrapper every category module calls at import time —
    equivalent to `get_registry().register(feature)`."""
    _REGISTRY.register(feature)
