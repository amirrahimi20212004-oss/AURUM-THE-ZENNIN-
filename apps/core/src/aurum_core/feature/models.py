"""The feature lifecycle records, built to the same discipline as `forecast`.

M99 made retrospective forecast-writing unrepresentable by splitting the
claim from the outcome from the score. The same split applies here for the
same reason: a feature that can carry its own score can be made to look
useful, and a platform that has just spent four milestones killing its own
false discoveries should not hand features that privilege.

Three separations, each structural:

* a `Feature` is a definition and has **no value and no score** — it is what
  was computed, not what came out;
* a `FeatureObservation` is one value at one time and has **no score**;
* a `FeatureScore` is written by a scorer that **must not be the feature's
  own producer**, enforced by the registry.

`FeatureReliability` is the aggregate, and it is the only record that
carries a verdict. It cannot be constructed ACTIVE without having passed
every gate in `governance`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Literal

FeatureStatus = Literal["UNTESTED", "DEAD", "CANDIDATE", "ACTIVE"]
"""* `UNTESTED` — no resolved forecast has used it yet.
* `DEAD` — tested and failed at least one gate.
* `CANDIDATE` — survives its own null but not the family-wide correction.
* `ACTIVE` — survives every gate in `governance.FEATURE_GATES`.
"""

Recoverability = Literal["NOVEL", "PARTIAL", "SYNTHETIC", "UNKNOWN"]
"""Whether price already contains the feature.

The brief asks for two states. There are three, because the boundary
between them is a number and hiding it inside a binary would make the
classification look more certain than the measurement is. `PARTIAL` is the
band where price explains a real but incomplete share of the feature, and a
caller that wants the binary reads `SYNTHETIC` as "do not spend a test on
this" and everything else as "worth testing".
"""


class FeatureError(ValueError):
    """Raised when a record would be malformed or unfalsifiable."""


@dataclass(frozen=True, slots=True)
class FeatureLineage:
    """Where a feature value came from, in enough detail to recompute it.

    `docs/18` FE-P2 requires that any historical feature value be
    recomputable forever. That needs the source, the code version and the
    inputs — a definition alone is not enough, because the same definition
    over a revised vendor series gives a different number.
    """

    source_id: str
    """The `information_registry` source this derives from. A feature with
    no source cannot exist — M106's first governance rule."""

    dataset: str
    transform: str
    transform_version: str
    input_symbols: tuple[str, ...]
    upstream_feature_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for attribute in ("source_id", "dataset", "transform", "transform_version"):
            if not getattr(self, attribute).strip():
                raise FeatureError(
                    f"lineage.{attribute} must be non-empty; a feature whose "
                    "origin cannot be named cannot be recomputed, and a value "
                    "that cannot be recomputed is not evidence"
                )


@dataclass(frozen=True, slots=True)
class Feature:
    """A feature definition. Carries no value and no score.

    `feature_id` is content-addressed over the definition — name, category,
    instrument, lineage and version — so the same definition always yields
    the same id and a changed definition always yields a different one. A
    feature cannot be edited; it is superseded by a new version.
    """

    feature_id: str
    name: str
    category: str
    instrument: str
    horizon: str
    created_at: datetime
    lineage: FeatureLineage
    version: str
    baseline_id: str
    """What a forecast using this feature must beat. Inherited from the
    forecast layer's rule that no claim exists without a declared baseline."""

    description: str = ""

    def __post_init__(self) -> None:
        for attribute in (
            "feature_id",
            "name",
            "category",
            "instrument",
            "horizon",
            "version",
            "baseline_id",
        ):
            if not getattr(self, attribute).strip():
                raise FeatureError(f"{attribute} must be a non-empty string")


@dataclass(frozen=True, slots=True)
class FeatureObservation:
    """One feature value at one time. Carries no score.

    `observed_at` is when the value became *knowable*, not when the
    underlying period ended. For a macro release those differ by weeks, and
    using the period end is the single easiest way to leak the future into
    a feature — which is why the field is named for the knowable moment and
    `period_end` is carried separately.
    """

    feature_id: str
    instrument: str
    observed_at: datetime
    value: Decimal
    period_end: datetime | None = None

    def __post_init__(self) -> None:
        if self.period_end is not None and self.period_end > self.observed_at:
            raise FeatureError(
                f"period_end {self.period_end} is after observed_at "
                f"{self.observed_at}: a value cannot be knowable before the "
                "period it summarises has ended"
            )


@dataclass(frozen=True, slots=True)
class FeatureScore:
    """One metric applied to one feature by one scorer.

    The registry refuses a score whose `scorer` is the feature's own
    producer, exactly as `forecast.registry` does for forecasts.
    """

    feature_id: str
    metric: str
    value: Decimal
    scorer: str
    scorer_version: str
    scored_at: datetime
    sample_size: int = 0

    def __post_init__(self) -> None:
        for attribute in ("metric", "scorer", "scorer_version"):
            if not getattr(self, attribute).strip():
                raise FeatureError(f"{attribute} must be a non-empty string")


@dataclass(frozen=True, slots=True)
class FeatureReliability:
    """What the record says one feature has been worth.

    The shape deliberately mirrors `causal_discovery.DriverReliability`:
    the same programme learned the same lesson twice, and a second record
    type with a different vocabulary for the same idea would let the two
    drift apart.
    """

    feature_id: str
    forecasts_using: int
    resolved: int
    delta_log_loss: Decimal
    """Baseline minus with-feature. **Positive means the feature helped**,
    because the losses are lower-is-better."""

    delta_brier: Decimal
    delta_calibration: Decimal
    delta_ev_bps: Decimal
    skill_z: Decimal
    empirical_p: Decimal | None
    family_size: int
    effective_sample: int
    information_gain: Decimal
    recoverability: Recoverability
    stability: Decimal
    """Agreement of sign across independent groups. A feature that helps on
    one instrument and hurts on the rest is not stable, however large its
    aggregate."""

    status: FeatureStatus
    failures: tuple[str, ...] = field(default_factory=tuple)
    """Which gates it failed. Empty exactly when `status` is ACTIVE."""
