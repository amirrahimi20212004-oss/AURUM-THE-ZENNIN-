"""Historical Similarity infrastructure tests (Milestone 5): matching,
insufficient-history honesty, feature distance, and the "no
probabilities/edge claims" contract (the result type structurally
cannot carry one). Pure functions — no database required.
"""

from decimal import Decimal

import pytest

from aurum_core.research.similarity import (
    HistoricalSample,
    SimilarityQuery,
    compute_feature_distance,
    find_similar_samples,
)


def _sample(
    *,
    sample_id: str,
    strategy_id: str = "trend_pullback",
    regime: str = "bull_trend",
    session: str = "london",
    volatility_class: str | None = None,
    feature_vector: dict[str, Decimal] | None = None,
    dataset_reference: str = "ds-1",
    snapshot_reference: str | None = "snap-1",
) -> HistoricalSample:
    return HistoricalSample(
        sample_id=sample_id,
        strategy_id=strategy_id,
        regime=regime,
        session=session,
        volatility_class=volatility_class,
        feature_vector=feature_vector or {"atr": Decimal("1.5")},
        dataset_reference=dataset_reference,
        snapshot_reference=snapshot_reference,
    )


def _query(**overrides: object) -> SimilarityQuery:
    defaults: dict[str, object] = {
        "strategy_id": "trend_pullback",
        "regime": "bull_trend",
        "session": "london",
        "volatility_class": None,
        "feature_vector": {"atr": Decimal("1.5")},
    }
    defaults.update(overrides)
    return SimilarityQuery(**defaults)  # type: ignore[arg-type]


def test_empty_pool_is_insufficient_history() -> None:
    result = find_similar_samples(query=_query(), pool=[])
    assert result.basis == "insufficient_history"
    assert result.historical_sample_count == 0
    assert result.matches == ()


def test_matching_samples_are_found_and_counted() -> None:
    pool = [_sample(sample_id="s1"), _sample(sample_id="s2")]
    result = find_similar_samples(query=_query(), pool=pool)
    assert result.basis == "matched"
    assert result.historical_sample_count == 2
    assert {m.sample_id for m in result.matches} == {"s1", "s2"}


def test_non_matching_strategy_id_is_excluded() -> None:
    pool = [_sample(sample_id="s1", strategy_id="other_strategy")]
    result = find_similar_samples(query=_query(), pool=pool)
    assert result.historical_sample_count == 0


def test_non_matching_regime_is_excluded() -> None:
    pool = [_sample(sample_id="s1", regime="bear_trend")]
    result = find_similar_samples(query=_query(), pool=pool)
    assert result.historical_sample_count == 0


def test_volatility_class_none_does_not_filter() -> None:
    pool = [_sample(sample_id="s1", volatility_class="elevated")]
    result = find_similar_samples(query=_query(volatility_class=None), pool=pool)
    assert result.historical_sample_count == 1


def test_volatility_class_filters_when_specified() -> None:
    pool = [
        _sample(sample_id="s1", volatility_class="elevated"),
        _sample(sample_id="s2", volatility_class="low"),
    ]
    result = find_similar_samples(query=_query(volatility_class="elevated"), pool=pool)
    assert result.historical_sample_count == 1
    assert result.matches[0].sample_id == "s1"


def test_dataset_references_restrict_the_search_pool() -> None:
    pool = [
        _sample(sample_id="s1", dataset_reference="ds-a"),
        _sample(sample_id="s2", dataset_reference="ds-b"),
    ]
    result = find_similar_samples(query=_query(dataset_references=("ds-a",)), pool=pool)
    assert result.historical_sample_count == 1
    assert result.matches[0].sample_id == "s1"


def test_matches_are_ordered_by_ascending_feature_distance() -> None:
    pool = [
        _sample(sample_id="far", feature_vector={"atr": Decimal("5.0")}),
        _sample(sample_id="near", feature_vector={"atr": Decimal("1.6")}),
    ]
    result = find_similar_samples(
        query=_query(feature_vector={"atr": Decimal("1.5")}), pool=pool
    )
    assert [m.sample_id for m in result.matches] == ["near", "far"]


def test_max_matches_caps_the_returned_matches_but_not_the_count() -> None:
    pool = [_sample(sample_id=f"s{i}") for i in range(5)]
    result = find_similar_samples(query=_query(), pool=pool, max_matches=2)
    assert result.historical_sample_count == 5
    assert len(result.matches) == 2


def test_dataset_and_snapshot_references_are_deduplicated_and_sorted() -> None:
    pool = [
        _sample(sample_id="s1", dataset_reference="ds-b", snapshot_reference="snap-b"),
        _sample(sample_id="s2", dataset_reference="ds-a", snapshot_reference="snap-a"),
        _sample(sample_id="s3", dataset_reference="ds-a", snapshot_reference=None),
    ]
    result = find_similar_samples(query=_query(), pool=pool)
    assert result.dataset_references == ("ds-a", "ds-b")
    assert result.snapshot_references == ("snap-a", "snap-b")


def test_compute_feature_distance_uses_only_shared_keys() -> None:
    distance = compute_feature_distance(
        {"atr": Decimal("2"), "only_in_query": Decimal("100")},
        {"atr": Decimal("5"), "only_in_sample": Decimal("100")},
    )
    assert distance == Decimal("3")


def test_compute_feature_distance_raises_without_shared_keys() -> None:
    with pytest.raises(ValueError, match="share no feature keys"):
        compute_feature_distance({"a": Decimal("1")}, {"b": Decimal("1")})


def test_result_never_carries_a_probability_or_edge_field() -> None:
    """Structural proof, not just a docstring claim: `SimilarityResult`'s
    fields are exhaustively counts/distances/references."""
    from dataclasses import fields

    from aurum_core.research.similarity import SimilarityResult

    field_names = {f.name for f in fields(SimilarityResult)}
    assert field_names == {
        "strategy_id",
        "regime",
        "session",
        "volatility_class",
        "historical_sample_count",
        "matches",
        "dataset_references",
        "snapshot_references",
        "basis",
    }
