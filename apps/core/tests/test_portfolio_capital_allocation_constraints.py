"""`portfolio.capital_allocation.constraints` tests -- pure, no
database. Every `AllocationParameters` instance used here deliberately
sets every constraint *not* under test to a lenient value, so each test
isolates exactly one behavior (mirrors this arc's own "verify math by
hand before locking into an assertion" discipline).
"""

from datetime import UTC, datetime
from decimal import Decimal

from aurum_core.portfolio.capital_allocation.constraints import (
    KNOWN_ALLOCATION_CONSTRAINT_TYPES,
    apply_allocation_constraints,
)
from aurum_core.portfolio.capital_allocation.facts import (
    OpportunityAllocationFacts,
    OpportunityClassification,
)
from aurum_core.portfolio.capital_allocation.scoring import AllocationParameters
from aurum_core.research.edge_lifecycle import Edge, EdgeHealth
from aurum_core.research.opportunity_ranking import (
    Opportunity,
    OpportunityRanking,
    OpportunityScore,
)

_NOW = datetime.now(UTC)
D = Decimal

_LENIENT = AllocationParameters(
    weights={"opportunity_rank_score": D(1)},
    min_cash_reserve_weight=D("0.0"),
    max_allocation_weight=D("1"),
    min_allocation_weight=D("0"),
    max_exposure_by_asset=D("1"),
    max_exposure_by_sector=D("1"),
    max_exposure_by_strategy=D("1"),
    max_portfolio_concentration_hhi=D("1"),
)


def _facts(
    opportunity_id: str,
    *,
    edge_type: str = "correlation",
    instrument: str = "unclassified",
    asset_class: str = "unclassified",
    sector: str = "unclassified",
    strategy_id: str = "unclassified",
) -> OpportunityAllocationFacts:
    edge_id = f"{opportunity_id}-edge"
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
            components={"regime_compatibility": D("0.5")},
            weights={"regime_compatibility": D("1")},
            overall_score=D("0.5"),
            created_at=_NOW,
        ),
        ranking=OpportunityRanking(
            opportunity_ranking_id=f"{opportunity_id}-rank",
            opportunity_id=opportunity_id,
            edge_id=edge_id,
            rank=1,
            overall_score=D("0.5"),
            confidence=D("0.5"),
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
            health_score=D("0.5"),
            confidence=D("0.5"),
            stability=D("0.5"),
            durability=D("0.5"),
            regime_consistency=D("0.5"),
            supporting_evidence_count=1,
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


def test_known_allocation_constraint_types_has_seven_members() -> None:
    assert {
        "max_allocation",
        "min_allocation",
        "max_exposure_by_asset",
        "max_exposure_by_sector",
        "max_exposure_by_strategy",
        "cash_reserve",
        "portfolio_concentration_limit",
    } == KNOWN_ALLOCATION_CONSTRAINT_TYPES


# --- cash_reserve -------------------------------------------------


def test_cash_reserve_not_breached_when_input_meets_minimum() -> None:
    pool = (_facts("a"),)
    result = apply_allocation_constraints(
        pool,
        {"a": D("1")},
        parameters=_LENIENT,
        raw_cash_reserve_weight_input=D("0.1"),
        effective_cash_reserve_weight=D("0.1"),
    )
    cash_records = [r for r in result.records if r.constraint_type == "cash_reserve"]
    assert len(cash_records) == 1
    assert cash_records[0].breached is False
    assert cash_records[0].action_taken == "none"


def test_cash_reserve_breached_when_input_below_minimum() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)}, min_cash_reserve_weight=D("0.2")
    )
    pool = (_facts("a"),)
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.8")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0.05"),
        effective_cash_reserve_weight=D("0.2"),
    )
    cash_records = [r for r in result.records if r.constraint_type == "cash_reserve"]
    assert cash_records[0].breached is True
    assert cash_records[0].action_taken == "raised"
    assert cash_records[0].limit_value == D("0.2")
    assert cash_records[0].observed_value == D("0.05")


# --- max_allocation -------------------------------------------------


def test_max_allocation_not_breached_below_ceiling() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)}, max_allocation_weight=D("0.5")
    )
    pool = (_facts("a"),)
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.3")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    assert not any(r.constraint_type == "max_allocation" for r in result.records)
    assert result.final_weights["a"] == D("0.3")


def test_max_allocation_caps_and_records_breach() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)}, max_allocation_weight=D("0.35")
    )
    pool = (_facts("a"),)
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.5")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    assert result.final_weights["a"] == D("0.35")
    max_records = [r for r in result.records if r.constraint_type == "max_allocation"]
    assert len(max_records) == 1
    assert max_records[0].breached is True
    assert max_records[0].action_taken == "capped"
    assert max_records[0].observed_value == D("0.5")
    assert max_records[0].limit_value == D("0.35")


def test_max_allocation_exactly_at_ceiling_is_not_breached() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)}, max_allocation_weight=D("0.35")
    )
    pool = (_facts("a"),)
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.35")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    assert not any(r.constraint_type == "max_allocation" for r in result.records)


# --- min_allocation -------------------------------------------------


def test_min_allocation_excludes_and_records_breach() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)},
        max_allocation_weight=D("1"),
        min_allocation_weight=D("0.05"),
    )
    pool = (_facts("a"),)
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.01")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    assert result.final_weights["a"] == D("0")
    min_records = [r for r in result.records if r.constraint_type == "min_allocation"]
    assert len(min_records) == 1
    assert min_records[0].breached is True
    assert min_records[0].action_taken == "excluded"


def test_min_allocation_exactly_at_floor_is_not_excluded() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)},
        max_allocation_weight=D("1"),
        min_allocation_weight=D("0.05"),
    )
    pool = (_facts("a"),)
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.05")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    assert result.final_weights["a"] == D("0.05")
    assert not any(r.constraint_type == "min_allocation" for r in result.records)


def test_min_allocation_not_breached_above_floor() -> None:
    pool = (_facts("a"),)
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.5")},
        parameters=_LENIENT,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    assert not any(r.constraint_type == "min_allocation" for r in result.records)


# --- max_exposure_by_asset/sector/strategy -------------------------------------------------


def test_bucket_constraint_not_breached_reports_none_action() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)}, max_exposure_by_asset=D("0.6")
    )
    pool = (
        _facts("a", asset_class="metal"),
        _facts("b", asset_class="metal"),
    )
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.2"), "b": D("0.2")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    asset_records = [
        r for r in result.records if r.constraint_type == "max_exposure_by_asset"
    ]
    assert len(asset_records) == 1
    assert asset_records[0].breached is False
    assert asset_records[0].action_taken == "none"
    assert asset_records[0].target_reference == "metal"
    assert result.final_weights["a"] == D("0.2")
    assert result.final_weights["b"] == D("0.2")


def test_bucket_constraint_breached_scales_members_proportionally() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)},
        max_allocation_weight=D("1"),
        max_exposure_by_asset=D("0.5"),
    )
    pool = (
        _facts("a", asset_class="metal"),
        _facts("b", asset_class="metal"),
    )
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.4"), "b": D("0.4")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    # bucket total 0.8 > ceiling 0.5 -> scale = 0.5/0.8 = 0.625
    assert result.final_weights["a"] == D("0.4") * (D("0.5") / D("0.8"))
    assert result.final_weights["b"] == D("0.4") * (D("0.5") / D("0.8"))
    assert sum((result.final_weights["a"], result.final_weights["b"]), D(0)) == D("0.5")
    asset_records = [
        r for r in result.records if r.constraint_type == "max_exposure_by_asset"
    ]
    assert asset_records[0].breached is True
    assert asset_records[0].action_taken == "scaled_down"
    assert asset_records[0].observed_value == D("0.8")


def test_bucket_constraint_only_scales_breached_bucket() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)},
        max_allocation_weight=D("1"),
        max_exposure_by_asset=D("0.5"),
    )
    pool = (
        _facts("a", asset_class="metal"),
        _facts("b", asset_class="metal"),
        _facts("c", asset_class="index"),
    )
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.4"), "b": D("0.4"), "c": D("0.1")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    assert result.final_weights["c"] == D("0.1")
    asset_records = {
        r.target_reference: r
        for r in result.records
        if r.constraint_type == "max_exposure_by_asset"
    }
    assert asset_records["metal"].breached is True
    assert asset_records["index"].breached is False


def test_bucket_constraint_uses_unclassified_when_no_classification_given() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)}, max_exposure_by_sector=D("0.5")
    )
    pool = (_facts("a"), _facts("b"))
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.3"), "b": D("0.3")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    sector_records = [
        r for r in result.records if r.constraint_type == "max_exposure_by_sector"
    ]
    assert sector_records[0].target_reference == "unclassified"
    assert sector_records[0].breached is True


def test_max_exposure_by_strategy_groups_by_strategy_id() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)},
        max_allocation_weight=D("1"),
        max_exposure_by_strategy=D("0.3"),
    )
    pool = (
        _facts("a", strategy_id="s1"),
        _facts("b", strategy_id="s2"),
    )
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.4"), "b": D("0.2")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    strategy_records = {
        r.target_reference: r
        for r in result.records
        if r.constraint_type == "max_exposure_by_strategy"
    }
    assert strategy_records["s1"].breached is True
    assert strategy_records["s2"].breached is False
    assert result.final_weights["a"] == D("0.3")
    assert result.final_weights["b"] == D("0.2")


# --- portfolio_concentration_limit -------------------------------------------------


def test_concentration_limit_computes_hhi_correctly() -> None:
    pool = (_facts("a"), _facts("b"))
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.6"), "b": D("0.4")},
        parameters=_LENIENT,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    assert result.concentration_report is not None
    assert result.concentration_report.herfindahl_index == D("0.52")


def test_concentration_limit_is_report_only_never_alters_weights() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)},
        max_allocation_weight=D("1"),
        max_exposure_by_asset=D("1"),
        max_exposure_by_sector=D("1"),
        max_exposure_by_strategy=D("1"),
        max_portfolio_concentration_hhi=D("0.1"),
    )
    pool = (_facts("a"), _facts("b"))
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.6"), "b": D("0.4")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    assert result.final_weights["a"] == D("0.6")
    assert result.final_weights["b"] == D("0.4")
    concentration_records = [
        r
        for r in result.records
        if r.constraint_type == "portfolio_concentration_limit"
    ]
    assert concentration_records[0].breached is True
    assert concentration_records[0].action_taken == "reported_only"


def test_concentration_limit_absent_when_nothing_allocated() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)},
        max_allocation_weight=D("1"),
        min_allocation_weight=D("0.5"),
    )
    pool = (_facts("a"),)
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.1")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    assert result.final_weights["a"] == D("0")
    assert result.concentration_report is None
    assert not any(
        r.constraint_type == "portfolio_concentration_limit" for r in result.records
    )


# --- normalization invariant -------------------------------------------------


def test_final_cash_reserve_equals_one_minus_sum_of_final_weights() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)}, max_allocation_weight=D("0.3")
    )
    pool = (_facts("a"), _facts("b"), _facts("c"))
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.5"), "b": D("0.3"), "c": D("0.1")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0.1"),
        effective_cash_reserve_weight=D("0.1"),
    )
    total_final = sum(result.final_weights.values(), D(0))
    assert result.final_cash_reserve_weight == D(1) - total_final


def test_weights_never_negative_after_constraint_application() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)},
        max_allocation_weight=D("0.1"),
        min_allocation_weight=D("0.02"),
    )
    pool = (_facts("a"), _facts("b"))
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.5"), "b": D("0.01")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    assert all(w >= D(0) for w in result.final_weights.values())


def test_empty_pool_yields_empty_weights_and_full_cash_reserve() -> None:
    result = apply_allocation_constraints(
        (),
        {},
        parameters=_LENIENT,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    assert result.final_weights == {}
    assert result.final_cash_reserve_weight == D(1)
    assert result.concentration_report is None


# --- additional coverage -------------------------------------------------


def test_max_allocation_caps_multiple_opportunities_independently() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)},
        max_allocation_weight=D("0.3"),
        max_exposure_by_asset=D("1"),
        max_exposure_by_sector=D("1"),
        max_exposure_by_strategy=D("1"),
    )
    pool = (_facts("a"), _facts("b"), _facts("c"))
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.5"), "b": D("0.2"), "c": D("0.4")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    assert result.final_weights["a"] == D("0.3")
    assert result.final_weights["b"] == D("0.2")
    assert result.final_weights["c"] == D("0.3")
    max_records = [r for r in result.records if r.constraint_type == "max_allocation"]
    assert len(max_records) == 2


def test_min_allocation_excludes_only_the_low_weight_opportunity() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)},
        max_allocation_weight=D("1"),
        min_allocation_weight=D("0.05"),
        max_exposure_by_asset=D("1"),
        max_exposure_by_sector=D("1"),
        max_exposure_by_strategy=D("1"),
    )
    pool = (_facts("a"), _facts("b"))
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.02"), "b": D("0.9")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    assert result.final_weights["a"] == D(0)
    assert result.final_weights["b"] == D("0.9")


def test_bucket_constraint_with_single_opportunity_bucket_never_breaches_if_under() -> (
    None
):
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)},
        max_allocation_weight=D("1"),
        max_exposure_by_sector=D("0.5"),
    )
    pool = (_facts("a", sector="energy"),)
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.3")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    sector_records = [
        r for r in result.records if r.constraint_type == "max_exposure_by_sector"
    ]
    assert sector_records[0].breached is False


def test_bucket_constraint_scaled_weights_sum_exactly_to_ceiling() -> None:
    """Chosen so `ceiling / total` (`0.3 / 0.6 = 0.5`) divides exactly
    -- a ratio like `0.4 / 0.9` would still be mathematically correct
    but only correct to 28 significant digits, not exactly equal to a
    short literal like `D('0.4')` once summed back up."""
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)},
        max_allocation_weight=D("1"),
        max_exposure_by_asset=D("1"),
        max_exposure_by_sector=D("0.3"),
        max_exposure_by_strategy=D("1"),
    )
    pool = (
        _facts("a", sector="energy"),
        _facts("b", sector="energy"),
        _facts("c", sector="energy"),
    )
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.2"), "b": D("0.2"), "c": D("0.2")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    total = sum(
        (
            result.final_weights["a"],
            result.final_weights["b"],
            result.final_weights["c"],
        ),
        D(0),
    )
    assert total == D("0.3")


def test_multiple_bucket_dimensions_evaluated_independently() -> None:
    params = AllocationParameters(
        weights={"opportunity_rank_score": D(1)},
        max_allocation_weight=D("1"),
        max_exposure_by_asset=D("1"),
        max_exposure_by_sector=D("0.3"),
        max_exposure_by_strategy=D("1"),
    )
    pool = (
        _facts("a", asset_class="metal", sector="energy", strategy_id="s1"),
        _facts("b", asset_class="index", sector="energy", strategy_id="s2"),
    )
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.3"), "b": D("0.3")},
        parameters=params,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    asset_records = [
        r for r in result.records if r.constraint_type == "max_exposure_by_asset"
    ]
    sector_records = [
        r for r in result.records if r.constraint_type == "max_exposure_by_sector"
    ]
    assert all(not r.breached for r in asset_records)
    assert any(r.breached for r in sector_records)


def test_cash_reserve_record_target_reference_is_portfolio() -> None:
    pool = (_facts("a"),)
    result = apply_allocation_constraints(
        pool,
        {"a": D("1")},
        parameters=_LENIENT,
        raw_cash_reserve_weight_input=D("0.1"),
        effective_cash_reserve_weight=D("0.1"),
    )
    cash_records = [r for r in result.records if r.constraint_type == "cash_reserve"]
    assert cash_records[0].target_reference == "portfolio"


def test_concentration_record_target_reference_is_portfolio() -> None:
    pool = (_facts("a"), _facts("b"))
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.5"), "b": D("0.5")},
        parameters=_LENIENT,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    concentration_records = [
        r
        for r in result.records
        if r.constraint_type == "portfolio_concentration_limit"
    ]
    assert concentration_records[0].target_reference == "portfolio"


def test_single_opportunity_full_allocation_has_concentration_of_one() -> None:
    pool = (_facts("a"),)
    result = apply_allocation_constraints(
        pool,
        {"a": D("1")},
        parameters=_LENIENT,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    assert result.concentration_report is not None
    assert result.concentration_report.herfindahl_index == D("1")


def test_equally_split_four_way_has_concentration_of_one_quarter() -> None:
    pool = tuple(_facts(f"o{i}") for i in range(4))
    weights = {f"o{i}": D("0.25") for i in range(4)}
    result = apply_allocation_constraints(
        pool,
        weights,
        parameters=_LENIENT,
        raw_cash_reserve_weight_input=D("0"),
        effective_cash_reserve_weight=D("0"),
    )
    assert result.concentration_report is not None
    assert result.concentration_report.herfindahl_index == D("0.25")


def test_max_allocation_and_min_allocation_do_not_interfere_when_both_lenient() -> None:
    pool = (_facts("a"), _facts("b"))
    result = apply_allocation_constraints(
        pool,
        {"a": D("0.4"), "b": D("0.4")},
        parameters=_LENIENT,
        raw_cash_reserve_weight_input=D("0.2"),
        effective_cash_reserve_weight=D("0.2"),
    )
    assert result.final_weights["a"] == D("0.4")
    assert result.final_weights["b"] == D("0.4")
    assert not any(
        r.constraint_type in ("max_allocation", "min_allocation")
        for r in result.records
    )
