"""Edge Attribution (`docs/73` §6, ADR-0057) -- which conditions
strengthen an edge, which weaken it, and the proof that every verdict
reduces to two expectancies and a sample count."""

import pytest

from aurum_core.edge.metrics import compute_expectancy
from aurum_core.edge.observations import EdgeObservation
from aurum_core.edge.reports import MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY
from aurum_core.edge_intelligence.attribution import (
    ATTRIBUTION_CONDITIONS,
    EdgeAttribution,
    attribute_condition,
    attribute_edge,
)
from support.edge_intelligence_fixtures import D, make_observation, make_series


def _mixed() -> tuple[EdgeObservation, ...]:
    """Six strong observations in `trending`, six weak in `ranging` --
    a partition that genuinely differs from the whole sample."""
    strong = tuple(
        make_observation(r_multiple=D("3"), index=i, market_regime="trending")
        for i in range(6)
    )
    weak = tuple(
        make_observation(r_multiple=D("-1"), index=10 + i, market_regime="ranging")
        for i in range(6)
    )
    return strong + weak


def _attribution() -> EdgeAttribution:
    return attribute_edge(_mixed(), edge_id="edge-1")


# --- conditions covered ------------------------------------------------------------


def test_there_are_eight_attribution_conditions() -> None:
    assert len(ATTRIBUTION_CONDITIONS) == 8


@pytest.mark.parametrize("condition", ATTRIBUTION_CONDITIONS)
def test_condition_is_an_observation_field(condition: str) -> None:
    """Every attributed condition is already recorded by the shipped
    Milestone 16 observation row -- none invented here."""
    assert hasattr(make_observation(r_multiple=D("1")), condition)


@pytest.mark.parametrize("condition", ATTRIBUTION_CONDITIONS)
def test_every_condition_appears_in_the_attribution(condition: str) -> None:
    assert condition in {a.condition for a in _attribution().attributions}


def test_attribution_conditions_order_is_fixed() -> None:
    """Stable ordering is mandatory (milestone Determinism)."""
    conditions = [a.condition for a in _attribution().attributions]
    first_seen = list(dict.fromkeys(conditions))
    assert first_seen == [c for c in ATTRIBUTION_CONDITIONS if c in first_seen]


def test_values_within_a_condition_are_sorted() -> None:
    regimes = [
        a.value for a in _attribution().attributions if a.condition == "market_regime"
    ]
    assert regimes == sorted(regimes)


# --- verdicts ----------------------------------------------------------------------


def test_stronger_partition_strengthens() -> None:
    attribution = _attribution()
    trending = next(
        a
        for a in attribution.attributions
        if a.condition == "market_regime" and a.value == "trending"
    )
    assert trending.effect == "strengthens"


def test_weaker_partition_weakens() -> None:
    attribution = _attribution()
    ranging = next(
        a
        for a in attribution.attributions
        if a.condition == "market_regime" and a.value == "ranging"
    )
    assert ranging.effect == "weakens"


def test_uniform_partition_is_neutral() -> None:
    """A partition equal to the whole sample cannot strengthen or
    weaken it."""
    observations = make_series(["1"] * 10)
    attribution = attribute_edge(observations, edge_id="e")
    session = next(a for a in attribution.attributions if a.condition == "session")
    assert session.effect == "neutral"


@pytest.mark.parametrize("count", [0, 1, 2, 3, 4])
def test_thin_partition_is_insufficient_sample(count: int) -> None:
    """Below the shipped threshold, no verdict is drawn -- the partition
    is neither dropped nor judged."""
    assert count < MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY
    observations = make_series(["1"] * count)
    result = attribute_condition(
        observations,
        condition="session",
        value="london",
        baseline_expectancy=D("1"),
    )
    assert result.effect == "insufficient_sample"


@pytest.mark.parametrize("count", [5, 6, 10])
def test_sufficient_partition_receives_a_verdict(count: int) -> None:
    assert count >= MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY
    observations = make_series(["1"] * count)
    result = attribute_condition(
        observations,
        condition="session",
        value="london",
        baseline_expectancy=D("1"),
    )
    assert result.effect != "insufficient_sample"


def test_missing_baseline_yields_insufficient_sample() -> None:
    observations = make_series(["1"] * 10)
    result = attribute_condition(
        observations, condition="session", value="london", baseline_expectancy=None
    )
    assert result.effect == "insufficient_sample"


# --- evidence is explicit ----------------------------------------------------------


def test_every_attribution_carries_reasoning() -> None:
    assert all(a.reasoning for a in _attribution().attributions)


def test_reasoning_names_the_condition_and_value() -> None:
    attribution = _attribution()
    trending = next(
        a
        for a in attribution.attributions
        if a.condition == "market_regime" and a.value == "trending"
    )
    assert "market_regime=trending" in trending.reasoning


def test_reasoning_quotes_both_expectancies() -> None:
    """Every conclusion reduces to two expectancies and a count."""
    attribution = _attribution()
    trending = next(
        a
        for a in attribution.attributions
        if a.condition == "market_regime" and a.value == "trending"
    )
    assert str(trending.partition_expectancy) in trending.reasoning
    assert str(trending.baseline_expectancy) in trending.reasoning


def test_delta_is_the_difference_of_the_two_expectancies() -> None:
    attribution = _attribution()
    for a in attribution.attributions:
        if a.expectancy_delta is None:
            continue
        assert a.partition_expectancy is not None
        assert a.baseline_expectancy is not None
        assert a.expectancy_delta == a.partition_expectancy - a.baseline_expectancy


def test_insufficient_sample_has_no_delta() -> None:
    observations = make_series(["1"] * 2)
    result = attribute_condition(
        observations, condition="session", value="london", baseline_expectancy=D("1")
    )
    assert result.expectancy_delta is None


def test_baseline_is_the_whole_sample_expectancy() -> None:
    observations = _mixed()
    attribution = attribute_edge(observations, edge_id="e")
    assert attribution.baseline_expectancy == compute_expectancy(list(observations))


# --- summaries ---------------------------------------------------------------------


def test_strengthening_conditions_match_the_verdicts() -> None:
    attribution = _attribution()
    expected = tuple(
        f"{a.condition}={a.value}"
        for a in attribution.attributions
        if a.effect == "strengthens"
    )
    assert attribution.strengthening_conditions == expected


def test_weakening_conditions_match_the_verdicts() -> None:
    attribution = _attribution()
    expected = tuple(
        f"{a.condition}={a.value}"
        for a in attribution.attributions
        if a.effect == "weakens"
    )
    assert attribution.weakening_conditions == expected


def test_applicable_regimes_are_sorted_and_unique() -> None:
    regimes = _attribution().applicable_regimes
    assert list(regimes) == sorted(set(regimes))


def test_applicable_regimes_cover_the_observed_values() -> None:
    assert set(_attribution().applicable_regimes) == {"trending", "ranging"}


def test_applicable_assets_are_sorted_and_unique() -> None:
    assets = _attribution().applicable_assets
    assert list(assets) == sorted(set(assets))


def test_unresolved_observations_are_excluded_from_applicability() -> None:
    """An unresolved observation is no evidence that an edge applies."""
    observations = (make_observation(r_multiple=None, index=0, market_regime="rare"),)
    attribution = attribute_edge(observations, edge_id="e")
    assert "rare" not in attribution.applicable_regimes


# --- None handling and degenerate inputs -------------------------------------------


def test_none_condition_value_is_reported_as_unclassified() -> None:
    """Grouping `None` under a visible label keeps the partition counts
    summing to the sample; dropping them silently would not."""
    observations = (make_observation(r_multiple=D("1"), index=0, market_regime=None),)
    attribution = attribute_edge(observations, edge_id="e")
    values = {
        a.value for a in attribution.attributions if a.condition == "market_regime"
    }
    assert values == {"unclassified"}


def test_empty_observations_yield_an_empty_attribution() -> None:
    attribution = attribute_edge((), edge_id="e")
    assert attribution.attributions == ()
    assert attribution.baseline_expectancy is None


def test_empty_observations_still_carry_the_edge_id() -> None:
    assert attribute_edge((), edge_id="edge-x").edge_id == "edge-x"


def test_attribution_is_deterministic() -> None:
    observations = _mixed()
    assert attribute_edge(observations, edge_id="e") == attribute_edge(
        observations, edge_id="e"
    )


def test_attribution_is_order_independent() -> None:
    """Reordering the input must not change the attribution's content --
    only the chronological folds elsewhere depend on order."""
    observations = _mixed()
    forward = attribute_edge(observations, edge_id="e")
    reversed_result = attribute_edge(tuple(reversed(observations)), edge_id="e")
    assert {(a.condition, a.value, a.effect) for a in forward.attributions} == {
        (a.condition, a.value, a.effect) for a in reversed_result.attributions
    }


def test_attribution_is_frozen() -> None:
    attribution = _attribution()
    with pytest.raises(AttributeError):
        attribution.edge_id = "other"  # type: ignore[misc]


def test_partition_counts_sum_to_the_resolved_sample() -> None:
    """No observation is silently dropped from any condition."""
    observations = _mixed()
    attribution = attribute_edge(observations, edge_id="e")
    resolved = sum(1 for o in observations if o.r_multiple is not None)
    for condition in ATTRIBUTION_CONDITIONS:
        total = sum(
            a.resolved_count
            for a in attribution.attributions
            if a.condition == condition
        )
        assert total == resolved, condition
