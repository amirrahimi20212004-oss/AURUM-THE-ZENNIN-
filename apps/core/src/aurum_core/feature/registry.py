"""The feature registry — immutable, versioned, and unable to score itself.

Four rules, each enforced rather than documented:

1. **Immutable.** A feature id already present cannot be re-registered with
   a different definition. Re-registering the identical definition is a
   no-op, so a replayed pipeline is safe.
2. **Content-addressed.** The id must equal the hash of the definition, so
   a caller cannot register a feature under a borrowed identity.
3. **Cannot self-score.** A score whose `scorer` is the feature's own
   producer — its transform — is refused. A feature that grades its own
   contribution is not being measured.
4. **Observations cannot precede the feature.** A value observed before the
   feature was defined is either a clock error or a backfill pretending to
   be live, and both corrupt every downstream sample.
"""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from aurum_core.feature.identity import compute_feature_id
from aurum_core.feature.models import (
    Feature,
    FeatureError,
    FeatureObservation,
    FeatureScore,
)


class FeatureRegistry(Protocol):
    def register(self, feature: Feature) -> None: ...
    def record_observation(self, observation: FeatureObservation) -> None: ...
    def record_score(self, score: FeatureScore) -> None: ...
    def get(self, feature_id: str) -> Feature | None: ...
    def observations_for(self, feature_id: str) -> tuple[FeatureObservation, ...]: ...
    def scores_for(self, feature_id: str) -> tuple[FeatureScore, ...]: ...
    def all_features(self) -> tuple[Feature, ...]: ...
    def unscored_features(self) -> tuple[Feature, ...]: ...


class InMemoryFeatureRegistry:
    """Reference implementation. Deterministic ordering throughout, so a
    replay produces byte-identical output."""

    def __init__(self) -> None:
        self._features: dict[str, Feature] = {}
        self._observations: dict[str, list[FeatureObservation]] = {}
        self._scores: dict[str, list[FeatureScore]] = {}

    def register(self, feature: Feature) -> None:
        expected = compute_feature_id(
            name=feature.name,
            category=feature.category,
            instrument=feature.instrument,
            horizon=feature.horizon,
            version=feature.version,
            baseline_id=feature.baseline_id,
            source_id=feature.lineage.source_id,
            dataset=feature.lineage.dataset,
            transform=feature.lineage.transform,
            transform_version=feature.lineage.transform_version,
            input_symbols=feature.lineage.input_symbols,
        )
        if feature.feature_id != expected:
            raise FeatureError(
                f"feature_id {feature.feature_id} does not match its definition "
                f"(expected {expected}); a borrowed identity would let one "
                "feature inherit another's measured reliability"
            )
        existing = self._features.get(feature.feature_id)
        if existing is not None:
            if existing != feature:
                raise FeatureError(
                    f"{feature.feature_id} is already registered with a different "
                    "definition; features are immutable and are superseded by a "
                    "new version, never edited"
                )
            return
        self._features[feature.feature_id] = feature

    def record_observation(self, observation: FeatureObservation) -> None:
        feature = self._features.get(observation.feature_id)
        if feature is None:
            raise FeatureError(
                f"no feature registered for {observation.feature_id}; an "
                "observation without a definition cannot be interpreted"
            )
        if observation.observed_at < feature.created_at:
            raise FeatureError(
                f"observation at {observation.observed_at} precedes the feature's "
                f"creation at {feature.created_at}; a value that existed before "
                "its definition is a backfill wearing a live timestamp"
            )
        self._observations.setdefault(observation.feature_id, []).append(observation)

    def record_score(self, score: FeatureScore) -> None:
        feature = self._features.get(score.feature_id)
        if feature is None:
            raise FeatureError(f"no feature registered for {score.feature_id}")
        if score.scorer == feature.lineage.transform:
            raise FeatureError(
                f"{score.scorer!r} produced this feature and may not score it; "
                "a feature that grades its own contribution is not being measured"
            )
        self._scores.setdefault(score.feature_id, []).append(score)

    def get(self, feature_id: str) -> Feature | None:
        return self._features.get(feature_id)

    def observations_for(self, feature_id: str) -> tuple[FeatureObservation, ...]:
        return tuple(
            sorted(
                self._observations.get(feature_id, []),
                key=lambda o: (o.observed_at, o.instrument),
            )
        )

    def scores_for(self, feature_id: str) -> tuple[FeatureScore, ...]:
        return tuple(
            sorted(
                self._scores.get(feature_id, []),
                key=lambda s: (s.scored_at, s.metric, s.scorer),
            )
        )

    def all_features(self) -> tuple[Feature, ...]:
        return tuple(sorted(self._features.values(), key=lambda f: f.feature_id))

    def unscored_features(self) -> tuple[Feature, ...]:
        """Features with observations but no score — the ones carrying a
        claim nobody has checked. The equivalent of `forecast.registry`'s
        `dead_forecasts`, and it exists for the same reason: work that
        silently stops halfway is worse than work that never started."""
        return tuple(
            f
            for f in self.all_features()
            if self._observations.get(f.feature_id)
            and not self._scores.get(f.feature_id)
        )


def now_utc() -> datetime:
    raise FeatureError(
        "the registry never reads a clock; timestamps come from the data, so "
        "a replay reproduces exactly. Pass observed_at explicitly."
    )
