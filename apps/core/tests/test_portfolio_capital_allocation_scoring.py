"""`portfolio.capital_allocation.scoring` tests -- pure, no database.
Every dataclass involved (`Opportunity`, `OpportunityScore`,
`OpportunityRanking`, `Edge`, `EdgeHealth`, `OpportunityAllocationFacts`)
is hand-constructible without touching Postgres.
"""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.portfolio.capital_allocation.facts import (
    OpportunityAllocationFacts,
    OpportunityClassification,
)
from aurum_core.portfolio.capital_allocation.scoring import (
    KNOWN_ALLOCATION_INPUTS,
    AllocationParameters,
    compute_allocation_score,
    compute_diversification_scores,
    compute_exposure_headroom_scores,
    compute_recommended_weights,
    default_allocation_parameters,
)
from aurum_core.research.edge_lifecycle import Edge, EdgeHealth
from aurum_core.research.opportunity_ranking import (
    Opportunity,
    OpportunityRanking,
    OpportunityScore,
)

_NOW = datetime.now(UTC)
D = Decimal
_DEFAULT_CONFIDENCE = D("0.8")
_DEFAULT_HEALTH_SCORE = D("0.7")
_DEFAULT_STABILITY = D("0.6")
_DEFAULT_REGIME_COMPATIBILITY = D("0.9")


def _facts(
    *,
    opportunity_id: str = "opp-1",
    edge_id: str = "edge-1",
    edge_type: str = "correlation",
    rank: int = 1,
    confidence: Decimal = _DEFAULT_CONFIDENCE,
    health_score: Decimal = _DEFAULT_HEALTH_SCORE,
    stability: Decimal = _DEFAULT_STABILITY,
    regime_compatibility: Decimal = _DEFAULT_REGIME_COMPATIBILITY,
    instrument: str = "unclassified",
    asset_class: str = "unclassified",
    sector: str = "unclassified",
    strategy_id: str = "unclassified",
) -> OpportunityAllocationFacts:
    return OpportunityAllocationFacts(
        opportunity=Opportunity(
            opportunity_id=opportunity_id,
            edge_id=edge_id,
            regime_context=None,
            status="ranked",
            created_at=_NOW,
        ),
        score=OpportunityScore(
            opportunity_score_id=f"{opportunity_id}-score",
            opportunity_id=opportunity_id,
            components={"regime_compatibility": regime_compatibility},
            weights={"regime_compatibility": D("1")},
            overall_score=regime_compatibility,
            created_at=_NOW,
        ),
        ranking=OpportunityRanking(
            opportunity_ranking_id=f"{opportunity_id}-rank",
            opportunity_id=opportunity_id,
            edge_id=edge_id,
            rank=rank,
            overall_score=regime_compatibility,
            confidence=confidence,
            ranking_version=1,
            evaluation_timestamp=_NOW,
            created_at=_NOW,
        ),
        edge=Edge(
            edge_id=edge_id,
            edge_type=edge_type,
            regime_context=None,
            status="active",
            created_at=_NOW,
        ),
        edge_health=EdgeHealth(
            edge_health_id=f"{edge_id}-health",
            edge_id=edge_id,
            health_score=health_score,
            confidence=confidence,
            stability=stability,
            durability=D("0.5"),
            regime_consistency=D("0.5"),
            supporting_evidence_count=3,
            last_validation=_NOW,
            version=1,
            created_at=_NOW,
        ),
        classification=OpportunityClassification(
            instrument=instrument,
            asset_class=asset_class,
            sector=sector,
            strategy_id=strategy_id,
        ),
        supporting_explanation=None,
    )


# --- AllocationParameters -------------------------------------------------


def test_default_allocation_parameters_weights_sum_to_one() -> None:
    params = default_allocation_parameters()
    assert sum(params.weights.values(), D(0)) == D(1)


def test_default_allocation_parameters_version_is_stable_string() -> None:
    assert default_allocation_parameters().version == "capital-allocation-v1"


def test_allocation_parameters_rejects_empty_weights() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        AllocationParameters(weights={})


def test_allocation_parameters_rejects_negative_weight() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        AllocationParameters(weights={"edge_health": D("-0.1"), "x": D("1.1")})


def test_allocation_parameters_rejects_weights_not_summing_to_one() -> None:
    with pytest.raises(ValueError, match="sum to exactly 1"):
        AllocationParameters(weights={"edge_health": D("0.5")})


def test_allocation_parameters_rejects_min_cash_reserve_weight_above_one() -> None:
    with pytest.raises(ValueError, match="min_cash_reserve_weight"):
        AllocationParameters(min_cash_reserve_weight=D("1.5"))


def test_allocation_parameters_rejects_min_cash_reserve_weight_below_zero() -> None:
    with pytest.raises(ValueError, match="min_cash_reserve_weight"):
        AllocationParameters(min_cash_reserve_weight=D("-0.1"))


def test_allocation_parameters_rejects_max_allocation_weight_zero() -> None:
    with pytest.raises(ValueError, match="max_allocation_weight"):
        AllocationParameters(max_allocation_weight=D("0"))


def test_allocation_parameters_rejects_max_allocation_weight_above_one() -> None:
    with pytest.raises(ValueError, match="max_allocation_weight"):
        AllocationParameters(max_allocation_weight=D("1.1"))


def test_allocation_parameters_rejects_min_allocation_weight_ge_max() -> None:
    with pytest.raises(ValueError, match="min_allocation_weight"):
        AllocationParameters(
            max_allocation_weight=D("0.2"), min_allocation_weight=D("0.2")
        )


def test_allocation_parameters_rejects_negative_min_allocation_weight() -> None:
    with pytest.raises(ValueError, match="min_allocation_weight"):
        AllocationParameters(min_allocation_weight=D("-0.01"))


@pytest.mark.parametrize(
    "field_name",
    [
        "max_exposure_by_asset",
        "max_exposure_by_sector",
        "max_exposure_by_strategy",
        "max_portfolio_concentration_hhi",
    ],
)
def test_allocation_parameters_rejects_zero_ceiling(field_name: str) -> None:
    with pytest.raises(ValueError, match=field_name):
        AllocationParameters(**{field_name: D("0")})  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "field_name",
    [
        "max_exposure_by_asset",
        "max_exposure_by_sector",
        "max_exposure_by_strategy",
        "max_portfolio_concentration_hhi",
    ],
)
def test_allocation_parameters_rejects_ceiling_above_one(field_name: str) -> None:
    with pytest.raises(ValueError, match=field_name):
        AllocationParameters(**{field_name: D("1.5")})  # type: ignore[arg-type]


def test_allocation_parameters_accepts_valid_custom_configuration() -> None:
    params = AllocationParameters(
        weights={"edge_health": D("1")},
        min_cash_reserve_weight=D("0.05"),
        max_allocation_weight=D("0.5"),
        min_allocation_weight=D("0"),
    )
    assert params.min_cash_reserve_weight == D("0.05")


def test_known_allocation_inputs_matches_default_weight_keys() -> None:
    assert set(default_allocation_parameters().weights) == KNOWN_ALLOCATION_INPUTS


# --- compute_diversification_scores -------------------------------------------------


def test_diversification_score_is_one_for_unique_edge_type() -> None:
    pool = (_facts(opportunity_id="a", edge_type="correlation"),)
    scores = compute_diversification_scores(pool)
    assert scores["a"] == D(1)


def test_diversification_score_is_split_for_shared_edge_type() -> None:
    pool = (
        _facts(opportunity_id="a", edge_type="correlation"),
        _facts(opportunity_id="b", edge_type="correlation"),
    )
    scores = compute_diversification_scores(pool)
    assert scores["a"] == D("0.5")
    assert scores["b"] == D("0.5")


def test_diversification_score_mixed_edge_types() -> None:
    pool = (
        _facts(opportunity_id="a", edge_type="correlation"),
        _facts(opportunity_id="b", edge_type="correlation"),
        _facts(opportunity_id="c", edge_type="cointegration"),
    )
    scores = compute_diversification_scores(pool)
    assert scores["a"] == D("0.5")
    assert scores["b"] == D("0.5")
    assert scores["c"] == D("1")


def test_diversification_score_empty_pool_returns_empty_dict() -> None:
    assert compute_diversification_scores(()) == {}


def test_diversification_score_four_sharing_same_edge_type() -> None:
    pool = tuple(_facts(opportunity_id=f"o{i}", edge_type="lead_lag") for i in range(4))
    scores = compute_diversification_scores(pool)
    for opportunity_id in ("o0", "o1", "o2", "o3"):
        assert scores[opportunity_id] == D("0.25")


# --- compute_exposure_headroom_scores -------------------------------------------------


def test_exposure_headroom_score_is_one_with_no_existing_positions() -> None:
    pool = (_facts(opportunity_id="a", instrument="XAU/USD"),)
    scores = compute_exposure_headroom_scores(pool, existing_positions=())
    assert scores["a"] == D(1)


def test_exposure_headroom_score_reduced_by_matching_positions() -> None:
    from aurum_contracts import DecimalValue

    from aurum_core.risk import OpenExposure

    positions = (
        OpenExposure(
            strategy_id="s1",
            direction="long",
            instrument="XAU/USD",
            approved_cash_risk=DecimalValue.from_decimal(D("10"), scale=2),
            opened_at=_NOW,
        ),
        OpenExposure(
            strategy_id="s2",
            direction="short",
            instrument="XAU/USD",
            approved_cash_risk=DecimalValue.from_decimal(D("5"), scale=2),
            opened_at=_NOW,
        ),
    )
    pool = (
        _facts(opportunity_id="a", instrument="XAU/USD"),
        _facts(opportunity_id="b", instrument="EUR/USD"),
    )
    scores = compute_exposure_headroom_scores(pool, existing_positions=positions)
    assert scores["a"] == D(1) / D(3)
    assert scores["b"] == D(1)


def test_exposure_headroom_score_unaffected_by_non_matching_instrument() -> None:
    from aurum_contracts import DecimalValue

    from aurum_core.risk import OpenExposure

    positions = (
        OpenExposure(
            strategy_id="s1",
            direction="long",
            instrument="US30/USD",
            approved_cash_risk=DecimalValue.from_decimal(D("10"), scale=2),
            opened_at=_NOW,
        ),
    )
    pool = (_facts(opportunity_id="a", instrument="XAU/USD"),)
    scores = compute_exposure_headroom_scores(pool, existing_positions=positions)
    assert scores["a"] == D(1)


# --- compute_allocation_score -------------------------------------------------


def test_compute_allocation_score_worked_example() -> None:
    facts = _facts(
        rank=1,
        confidence=D("0.8"),
        health_score=D("0.7"),
        stability=D("0.6"),
        regime_compatibility=D("0.9"),
    )
    score, components = compute_allocation_score(
        facts,
        diversification_score=D(1),
        exposure_headroom_score=D(1),
        parameters=default_allocation_parameters(),
    )
    assert score == D("0.845")
    assert components["opportunity_rank_score"] == D(1)
    assert components["opportunity_confidence"] == D("0.8")
    assert components["edge_health"] == D("0.7")
    assert components["statistical_stability"] == D("0.6")
    assert components["regime_compatibility"] == D("0.9")
    assert components["diversification_score"] == D(1)
    assert components["exposure_headroom_score"] == D(1)


def test_compute_allocation_score_rank_two_halves_rank_component() -> None:
    facts = _facts(rank=2)
    _, components = compute_allocation_score(
        facts,
        diversification_score=D(1),
        exposure_headroom_score=D(1),
        parameters=default_allocation_parameters(),
    )
    assert components["opportunity_rank_score"] == D("0.5")


def test_compute_allocation_score_rank_four() -> None:
    facts = _facts(rank=4)
    _, components = compute_allocation_score(
        facts,
        diversification_score=D(1),
        exposure_headroom_score=D(1),
        parameters=default_allocation_parameters(),
    )
    assert components["opportunity_rank_score"] == D("0.25")


def test_compute_allocation_score_is_bounded_zero_to_one() -> None:
    facts = _facts(
        confidence=D(0),
        health_score=D(0),
        stability=D(0),
        regime_compatibility=D(0),
        rank=1000,
    )
    score, _ = compute_allocation_score(
        facts,
        diversification_score=D(0),
        exposure_headroom_score=D(0),
        parameters=default_allocation_parameters(),
    )
    assert D(0) <= score <= D(1)


def test_compute_allocation_score_missing_regime_compatibility_defaults_zero() -> None:
    facts = _facts(regime_compatibility=D("0.9"))
    stripped_score = OpportunityScore(
        opportunity_score_id=facts.score.opportunity_score_id,
        opportunity_id=facts.score.opportunity_id,
        components={},
        weights={},
        overall_score=D(0),
        created_at=_NOW,
    )
    import dataclasses

    stripped_facts = dataclasses.replace(facts, score=stripped_score)
    _, components = compute_allocation_score(
        stripped_facts,
        diversification_score=D(1),
        exposure_headroom_score=D(1),
        parameters=default_allocation_parameters(),
    )
    assert components["regime_compatibility"] == D(0)


def test_compute_allocation_score_respects_custom_weights() -> None:
    facts = _facts(
        rank=1,
        confidence=D(0),
        health_score=D(0),
        stability=D(0),
        regime_compatibility=D(0),
    )
    params = AllocationParameters(weights={"opportunity_rank_score": D(1)})
    score, _ = compute_allocation_score(
        facts,
        diversification_score=D(0),
        exposure_headroom_score=D(0),
        parameters=params,
    )
    assert score == D(1)


def test_compute_allocation_score_components_dict_has_seven_keys() -> None:
    facts = _facts()
    _, components = compute_allocation_score(
        facts,
        diversification_score=D(1),
        exposure_headroom_score=D(1),
        parameters=default_allocation_parameters(),
    )
    assert set(components) == KNOWN_ALLOCATION_INPUTS


# --- compute_recommended_weights -------------------------------------------------


def test_compute_recommended_weights_empty_pool_returns_empty() -> None:
    assert compute_recommended_weights({}, cash_reserve_weight=D("0.1")) == {}


def test_compute_recommended_weights_proportional_split() -> None:
    weights = compute_recommended_weights(
        {"a": D("0.6"), "b": D("0.4")}, cash_reserve_weight=D("0.1")
    )
    assert weights["a"] == D("0.54")
    assert weights["b"] == D("0.36")


def test_compute_recommended_weights_sums_to_investable_fraction() -> None:
    weights = compute_recommended_weights(
        {"a": D("0.3"), "b": D("0.5"), "c": D("0.2")}, cash_reserve_weight=D("0.2")
    )
    assert sum(weights.values(), D(0)) == D("0.8")


def test_compute_recommended_weights_equal_split_when_all_scores_zero() -> None:
    weights = compute_recommended_weights(
        {"a": D(0), "b": D(0)}, cash_reserve_weight=D("0.2")
    )
    assert weights["a"] == D("0.4")
    assert weights["b"] == D("0.4")


def test_compute_recommended_weights_single_opportunity_gets_full_investable() -> None:
    weights = compute_recommended_weights({"a": D("0.5")}, cash_reserve_weight=D("0.1"))
    assert weights["a"] == D("0.9")


def test_compute_recommended_weights_zero_cash_reserve() -> None:
    weights = compute_recommended_weights(
        {"a": D("1"), "b": D("1")}, cash_reserve_weight=D(0)
    )
    assert weights["a"] == D("0.5")
    assert weights["b"] == D("0.5")


def test_compute_recommended_weights_full_cash_reserve_yields_zero_weights() -> None:
    weights = compute_recommended_weights(
        {"a": D("1"), "b": D("1")}, cash_reserve_weight=D("1")
    )
    assert weights["a"] == D(0)
    assert weights["b"] == D(0)


def test_compute_recommended_weights_three_way_proportional_split() -> None:
    weights = compute_recommended_weights(
        {"a": D("0.2"), "b": D("0.3"), "c": D("0.5")}, cash_reserve_weight=D(0)
    )
    assert weights["a"] == D("0.2")
    assert weights["b"] == D("0.3")
    assert weights["c"] == D("0.5")


def test_compute_recommended_weights_equal_split_five_way() -> None:
    scores = {f"o{i}": D(0) for i in range(5)}
    weights = compute_recommended_weights(scores, cash_reserve_weight=D(0))
    for value in weights.values():
        assert value == D("0.2")


def test_compute_recommended_weights_preserves_all_opportunity_ids() -> None:
    scores = {"a": D("0.7"), "b": D("0.2"), "c": D("0.1")}
    weights = compute_recommended_weights(scores, cash_reserve_weight=D("0.1"))
    assert set(weights) == set(scores)


# --- additional AllocationParameters coverage -------------------------------------------------


def test_allocation_parameters_accepts_cash_reserve_weight_of_exactly_one() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)}, min_cash_reserve_weight=D("1")
    )
    assert params.min_cash_reserve_weight == D("1")


def test_allocation_parameters_accepts_cash_reserve_weight_of_exactly_zero() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)}, min_cash_reserve_weight=D("0")
    )
    assert params.min_cash_reserve_weight == D("0")


def test_allocation_parameters_accepts_max_allocation_weight_of_exactly_one() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)}, max_allocation_weight=D("1")
    )
    assert params.max_allocation_weight == D("1")


def test_allocation_parameters_rejects_two_weight_keys_not_summing_to_one() -> None:
    with pytest.raises(ValueError, match="sum to exactly 1"):
        AllocationParameters(
            weights={"edge_health": D("0.4"), "statistical_stability": D("0.4")}
        )


def test_allocation_parameters_accepts_two_weight_keys_summing_to_one() -> None:
    params = AllocationParameters(
        weights={"edge_health": D("0.4"), "statistical_stability": D("0.6")}
    )
    assert sum(params.weights.values(), D(0)) == D(1)


def test_allocation_parameters_default_max_allocation_weight_is_035() -> None:
    assert default_allocation_parameters().max_allocation_weight == D("0.35")


def test_allocation_parameters_default_min_allocation_weight_is_001() -> None:
    assert default_allocation_parameters().min_allocation_weight == D("0.01")


def test_allocation_parameters_default_concentration_ceiling_is_060() -> None:
    assert default_allocation_parameters().max_portfolio_concentration_hhi == D("0.60")


# --- additional compute_allocation_score coverage -------------------------------------------------


def test_compute_allocation_score_ignores_extraneous_score_components() -> None:
    facts = _facts(regime_compatibility=D("0.9"))
    import dataclasses

    extra_score = dataclasses.replace(
        facts.score,
        components={
            "regime_compatibility": D("0.9"),
            "some_future_component": D("0.3"),
        },
    )
    extended_facts = dataclasses.replace(facts, score=extra_score)
    score, components = compute_allocation_score(
        extended_facts,
        diversification_score=D(1),
        exposure_headroom_score=D(1),
        parameters=default_allocation_parameters(),
    )
    assert "some_future_component" not in components
    assert score == D("0.845")


def test_compute_allocation_score_all_components_at_max_yields_score_one() -> None:
    facts = _facts(
        rank=1,
        confidence=D(1),
        health_score=D(1),
        stability=D(1),
        regime_compatibility=D(1),
    )
    score, _ = compute_allocation_score(
        facts,
        diversification_score=D(1),
        exposure_headroom_score=D(1),
        parameters=default_allocation_parameters(),
    )
    assert score == D(1)


def test_compute_allocation_score_all_components_at_zero_yields_score_zero() -> None:
    facts = _facts(
        rank=10_000_000,
        confidence=D(0),
        health_score=D(0),
        stability=D(0),
        regime_compatibility=D(0),
    )
    score, _ = compute_allocation_score(
        facts,
        diversification_score=D(0),
        exposure_headroom_score=D(0),
        parameters=default_allocation_parameters(),
    )
    assert score < D("0.0001")
