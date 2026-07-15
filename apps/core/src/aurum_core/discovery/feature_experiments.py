"""Feature experiments (Milestone 20 task brief "Feature Experiments"):
"Create deterministic experiment objects capable of testing: Single
feature, Feature pairs, Feature interactions, Feature transformations
... The framework must NEVER assume these work. Its purpose is to
determine whether they work."

**Vocabulary, not detector** (the same discipline `edge.orb`'s SMC/ORB
fields and `edge.observations`'s honesty statement already established
for this platform): this module does not compute entropy, Hawkes
volatility, market profile, swing geometry, or any other feature named
only as an illustrative example in the task brief. It accepts
caller-supplied `(feature_values, outcome)` sample pairs -- already
computed elsewhere, by whichever module owns that computation -- and
gives `discovery.feature_importance`/`discovery.validation` a single,
generic shape to operate over. A `FeatureExperiment` never assumes any
feature it names actually predicts anything; that determination is
exactly what the rest of this package exists to make.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

from aurum_core.discovery.vocabulary import ALL_INSTRUMENT_CLASSES

FeatureExperimentKind = Literal[
    "single_feature", "feature_pair", "feature_interaction", "feature_transformation"
]

ALL_FEATURE_EXPERIMENT_KINDS: frozenset[str] = frozenset(
    {
        "single_feature",
        "feature_pair",
        "feature_interaction",
        "feature_transformation",
    }
)

_EXPECTED_FEATURE_ID_COUNT: dict[str, int] = {
    "single_feature": 1,
    "feature_transformation": 1,
    "feature_pair": 2,
    "feature_interaction": 2,
}


class FeatureExperimentError(ValueError):
    """A `FeatureExperiment`/`FeatureSample` construction violated this
    module's rules."""


@dataclass(frozen=True, slots=True, kw_only=True)
class FeatureSample:
    """One already-realised, already-resolved observation: the feature
    value(s) under test at the moment a trade could have been taken, and
    the realised R-multiple outcome that actually followed. Every field
    beyond `feature_values`/`outcome_r`/`observed_at` is optional
    grouping metadata (`discovery.feature_importance`'s regime/
    cross-instrument/cross-timeframe methods use it); `None` means
    "unknown", grouped as its own honest bucket, never silently dropped."""

    feature_values: dict[str, Decimal]
    outcome_r: Decimal
    observed_at: datetime
    regime: str | None = None
    instrument_class: str | None = None
    timeframe: str | None = None

    def __post_init__(self) -> None:
        if len(self.feature_values) == 0:
            raise FeatureExperimentError(
                "feature_values must contain at least one entry"
            )
        if (
            self.instrument_class is not None
            and self.instrument_class not in ALL_INSTRUMENT_CLASSES
        ):
            raise FeatureExperimentError(
                f"instrument_class must be one of {sorted(ALL_INSTRUMENT_CLASSES)} "
                f"or None (Version 1 instrument scope), got {self.instrument_class!r}"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class FeatureExperiment:
    """A named, deterministic evaluation of one or more features over an
    explicit, caller-supplied sample set. `feature_ids` states which keys
    of each sample's `feature_values` this experiment concerns --
    exactly one for `single_feature`/`feature_transformation`, exactly
    two for `feature_pair`/`feature_interaction` (task brief's own
    fixed-arity reading of "pairs" and "interactions"; testing three or
    more features at once is out of this milestone's scope, not silently
    supported under a misleading name)."""

    experiment_id: str
    kind: FeatureExperimentKind
    feature_ids: tuple[str, ...]
    description: str
    samples: tuple[FeatureSample, ...]

    def __post_init__(self) -> None:
        if not self.experiment_id.strip():
            raise FeatureExperimentError("experiment_id must be a non-empty string")
        if self.kind not in ALL_FEATURE_EXPERIMENT_KINDS:
            raise FeatureExperimentError(
                f"kind must be one of {sorted(ALL_FEATURE_EXPERIMENT_KINDS)}, "
                f"got {self.kind!r}"
            )
        if not self.description.strip():
            raise FeatureExperimentError("description must be a non-empty string")
        expected_count = _EXPECTED_FEATURE_ID_COUNT[self.kind]
        if len(self.feature_ids) != expected_count:
            raise FeatureExperimentError(
                f"kind {self.kind!r} requires exactly {expected_count} feature_ids, "
                f"got {len(self.feature_ids)}"
            )
        if len(set(self.feature_ids)) != len(self.feature_ids):
            raise FeatureExperimentError("feature_ids must not contain duplicates")
        for sample in self.samples:
            missing = [
                fid for fid in self.feature_ids if fid not in sample.feature_values
            ]
            if missing:
                raise FeatureExperimentError(
                    f"sample observed_at={sample.observed_at.isoformat()} is missing "
                    f"required feature_values keys: {missing}"
                )


def create_feature_experiment(
    *,
    experiment_id: str,
    kind: FeatureExperimentKind,
    feature_ids: tuple[str, ...],
    description: str,
    samples: tuple[FeatureSample, ...],
) -> FeatureExperiment:
    """Thin, named constructor (mirrors this platform's general
    preference for a `create_*` entry point alongside the dataclass
    itself, e.g. `challenger.challengers.create_challenger`) -- all
    validation lives in `FeatureExperiment.__post_init__`, this function
    adds nothing beyond a stable, discoverable call site."""
    return FeatureExperiment(
        experiment_id=experiment_id,
        kind=kind,
        feature_ids=feature_ids,
        description=description,
        samples=samples,
    )
