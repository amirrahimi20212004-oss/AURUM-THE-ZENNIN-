"""Tests for the Feature Registry.

The registry's job is to make four things impossible: editing a feature,
borrowing another feature's identity, scoring your own feature, and
recording a value that predates the definition. Each is tested as a
refusal, because a rule that cannot refuse is a rule that gets broken.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.feature import (
    Feature,
    FeatureError,
    FeatureLineage,
    FeatureObservation,
    FeatureScore,
    InMemoryFeatureRegistry,
    compute_feature_id,
)

CREATED = datetime(2020, 1, 1, tzinfo=UTC)
LINEAGE = FeatureLineage(
    source_id="sovereign_yields",
    dataset="sovereign_yields",
    transform="spread_then_change",
    transform_version="1.0",
    input_symbols=("SPY",),
)


def _feature(**kw: object) -> Feature:
    base: dict[str, object] = {
        "name": "yield_slope_10y_2y_change",
        "category": "sovereign_yields",
        "instrument": "SPY",
        "horizon": "5d",
        "version": "1.0",
        "baseline_id": "climatology/2.0",
        "created_at": CREATED,
        "lineage": LINEAGE,
    }
    base.update(kw)
    lineage = base["lineage"]
    assert isinstance(lineage, FeatureLineage)
    feature_id = compute_feature_id(
        name=str(base["name"]),
        category=str(base["category"]),
        instrument=str(base["instrument"]),
        horizon=str(base["horizon"]),
        version=str(base["version"]),
        baseline_id=str(base["baseline_id"]),
        source_id=lineage.source_id,
        dataset=lineage.dataset,
        transform=lineage.transform,
        transform_version=lineage.transform_version,
        input_symbols=lineage.input_symbols,
    )
    return Feature(feature_id=feature_id, **base)  # type: ignore[arg-type]


class TestLineage:
    def test_a_feature_needs_a_source(self) -> None:
        """M106's first governance rule, enforced at construction."""
        with pytest.raises(FeatureError, match="source_id"):
            FeatureLineage(
                source_id="  ",
                dataset="d",
                transform="t",
                transform_version="1.0",
                input_symbols=(),
            )

    def test_a_feature_needs_a_transform_version(self) -> None:
        with pytest.raises(FeatureError, match="transform_version"):
            FeatureLineage(
                source_id="s",
                dataset="d",
                transform="t",
                transform_version="",
                input_symbols=(),
            )


class TestIdentity:
    def test_the_same_definition_yields_the_same_id(self) -> None:
        assert _feature().feature_id == _feature().feature_id

    def test_description_and_creation_time_do_not_change_the_id(self) -> None:
        """Two people writing the same feature on different days must get the
        same id, or the registry fills with duplicates that look like
        independent evidence."""
        a = _feature()
        b = _feature(created_at=datetime(2024, 6, 1, tzinfo=UTC))
        assert a.feature_id == b.feature_id

    def test_any_definition_change_yields_a_different_id(self) -> None:
        base = _feature().feature_id
        for change in (
            {"name": "other"},
            {"instrument": "TLT"},
            {"horizon": "20d"},
            {"version": "2.0"},
            {"baseline_id": "random_walk/2.0"},
        ):
            assert _feature(**change).feature_id != base, change

    def test_a_lineage_change_yields_a_different_id(self) -> None:
        other = FeatureLineage(
            source_id="credit_indices",
            dataset="credit_indices",
            transform="spread_then_change",
            transform_version="1.0",
            input_symbols=("SPY",),
        )
        assert _feature(lineage=other).feature_id != _feature().feature_id


class TestRegistryRules:
    def test_a_borrowed_identity_is_refused(self) -> None:
        good = _feature()
        impostor = Feature(
            feature_id=good.feature_id,
            name="something_else",
            category=good.category,
            instrument=good.instrument,
            horizon=good.horizon,
            created_at=CREATED,
            lineage=LINEAGE,
            version="1.0",
            baseline_id="climatology/2.0",
        )
        registry = InMemoryFeatureRegistry()
        with pytest.raises(FeatureError, match="does not match its definition"):
            registry.register(impostor)

    def test_re_registering_the_identical_definition_is_a_no_op(self) -> None:
        """A replayed pipeline must be safe."""
        registry = InMemoryFeatureRegistry()
        registry.register(_feature())
        registry.register(_feature())
        assert len(registry.all_features()) == 1

    def test_editing_a_feature_is_refused(self) -> None:
        registry = InMemoryFeatureRegistry()
        f = _feature()
        registry.register(f)
        edited = Feature(
            feature_id=f.feature_id,
            name=f.name,
            category=f.category,
            instrument=f.instrument,
            horizon=f.horizon,
            created_at=CREATED,
            lineage=LINEAGE,
            version=f.version,
            baseline_id=f.baseline_id,
            description="changed",
        )
        with pytest.raises(FeatureError, match="immutable"):
            registry.register(edited)

    def test_a_feature_cannot_score_itself(self) -> None:
        registry = InMemoryFeatureRegistry()
        f = _feature()
        registry.register(f)
        with pytest.raises(FeatureError, match="may not score it"):
            registry.record_score(
                FeatureScore(
                    feature_id=f.feature_id,
                    metric="delta_log_loss",
                    value=Decimal("0.01"),
                    scorer=LINEAGE.transform,
                    scorer_version="1.0",
                    scored_at=CREATED,
                )
            )

    def test_a_different_scorer_is_accepted(self) -> None:
        registry = InMemoryFeatureRegistry()
        f = _feature()
        registry.register(f)
        registry.record_score(
            FeatureScore(
                feature_id=f.feature_id,
                metric="delta_log_loss",
                value=Decimal("0.01"),
                scorer="m107_measure",
                scorer_version="1.0",
                scored_at=CREATED,
            )
        )
        assert len(registry.scores_for(f.feature_id)) == 1

    def test_an_observation_before_the_definition_is_refused(self) -> None:
        """A backfill wearing a live timestamp corrupts every sample built
        from it."""
        registry = InMemoryFeatureRegistry()
        f = _feature()
        registry.register(f)
        with pytest.raises(FeatureError, match="precedes the feature"):
            registry.record_observation(
                FeatureObservation(
                    feature_id=f.feature_id,
                    instrument="SPY",
                    observed_at=datetime(2019, 1, 1, tzinfo=UTC),
                    value=Decimal(1),
                )
            )

    def test_an_observation_for_an_unregistered_feature_is_refused(self) -> None:
        registry = InMemoryFeatureRegistry()
        with pytest.raises(FeatureError, match="no feature registered"):
            registry.record_observation(
                FeatureObservation(
                    feature_id="ft1_nope",
                    instrument="SPY",
                    observed_at=CREATED,
                    value=Decimal(1),
                )
            )

    def test_a_value_knowable_before_its_period_ended_is_refused(self) -> None:
        """A macro release summarising a period cannot be knowable before
        that period is over."""
        with pytest.raises(FeatureError, match="cannot be knowable before"):
            FeatureObservation(
                feature_id="ft1_x",
                instrument="SPY",
                observed_at=CREATED,
                value=Decimal(1),
                period_end=datetime(2020, 6, 1, tzinfo=UTC),
            )

    def test_unscored_features_surfaces_claims_nobody_checked(self) -> None:
        registry = InMemoryFeatureRegistry()
        f = _feature()
        registry.register(f)
        registry.record_observation(
            FeatureObservation(
                feature_id=f.feature_id,
                instrument="SPY",
                observed_at=CREATED,
                value=Decimal(1),
            )
        )
        assert [x.feature_id for x in registry.unscored_features()] == [f.feature_id]
        registry.record_score(
            FeatureScore(
                feature_id=f.feature_id,
                metric="m",
                value=Decimal(0),
                scorer="m107_measure",
                scorer_version="1.0",
                scored_at=CREATED,
            )
        )
        assert registry.unscored_features() == ()

    def test_observations_come_back_in_deterministic_order(self) -> None:
        registry = InMemoryFeatureRegistry()
        f = _feature()
        registry.register(f)
        for day in (5, 1, 3):
            registry.record_observation(
                FeatureObservation(
                    feature_id=f.feature_id,
                    instrument="SPY",
                    observed_at=datetime(2021, 1, day, tzinfo=UTC),
                    value=Decimal(day),
                )
            )
        assert [o.value for o in registry.observations_for(f.feature_id)] == [
            Decimal(1),
            Decimal(3),
            Decimal(5),
        ]
