"""`portfolio.risk_governance.scoring` tests -- pure, no database.
Every dataclass involved (`Allocation`, `AllocationSnapshot`) is
hand-constructible without touching Postgres.
"""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.portfolio.capital_allocation import Allocation, AllocationSnapshot
from aurum_core.portfolio.risk_governance.scoring import (
    KNOWN_RISK_ASSESSMENT_DIMENSIONS,
    KNOWN_RISK_CONSTRAINT_TYPES,
    RiskGovernanceParameters,
    compute_base_assessment_scores,
    compute_constraint_compliance_score,
    compute_largest_allocation_weight,
    compute_overall_governance_score,
    default_risk_governance_parameters,
)

_NOW = datetime.now(UTC)
D = Decimal


_ZERO = D("0")


def _allocation(
    *,
    opportunity_id: str,
    allocation_set_id: str = "set-1",
    normalized_weight: Decimal,
    diversification_score: Decimal = _ZERO,
    exposure_headroom_score: Decimal = _ZERO,
    statistical_stability: Decimal = _ZERO,
    regime_compatibility: Decimal = _ZERO,
    edge_health: Decimal = _ZERO,
) -> Allocation:
    return Allocation(
        allocation_id=f"{opportunity_id}-alloc",
        allocation_set_id=allocation_set_id,
        opportunity_id=opportunity_id,
        edge_id=f"{opportunity_id}-edge",
        rank=1,
        allocation_score=normalized_weight,
        recommended_weight=normalized_weight,
        normalized_weight=normalized_weight,
        components={
            "diversification_score": diversification_score,
            "exposure_headroom_score": exposure_headroom_score,
            "statistical_stability": statistical_stability,
            "regime_compatibility": regime_compatibility,
            "edge_health": edge_health,
        },
        supporting_explanation_id=None,
        created_at=_NOW,
    )


def _snapshot(
    *,
    allocation_set_id: str = "set-1",
    total_allocated_weight: Decimal,
    cash_reserve_weight: Decimal,
    concentration_index: Decimal,
    exposure_by_asset: dict[str, Decimal] | None = None,
    exposure_by_sector: dict[str, Decimal] | None = None,
    exposure_by_strategy: dict[str, Decimal] | None = None,
) -> AllocationSnapshot:
    return AllocationSnapshot(
        allocation_snapshot_id=f"{allocation_set_id}-snap",
        allocation_set_id=allocation_set_id,
        total_allocated_weight=total_allocated_weight,
        cash_reserve_weight=cash_reserve_weight,
        concentration_index=concentration_index,
        exposure_by_asset=exposure_by_asset or {},
        exposure_by_sector=exposure_by_sector or {},
        exposure_by_strategy=exposure_by_strategy or {},
        opportunity_count=2,
        created_at=_NOW,
    )


# --- RiskGovernanceParameters -------------------------------------------------


def test_default_parameters_assessment_weights_sum_to_one() -> None:
    params = default_risk_governance_parameters()
    assert sum(params.assessment_weights.values(), D(0)) == D(1)


def test_default_parameters_version_is_stable_string() -> None:
    assert default_risk_governance_parameters().version == "risk-governance-v1"


def test_parameters_rejects_empty_assessment_weights() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        RiskGovernanceParameters(assessment_weights={})


def test_parameters_rejects_negative_assessment_weight() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        RiskGovernanceParameters(
            assessment_weights={"capital_preservation": D("-0.1"), "x": D("1.1")}
        )


def test_parameters_rejects_assessment_weights_not_summing_to_one() -> None:
    with pytest.raises(ValueError, match="sum to exactly 1"):
        RiskGovernanceParameters(assessment_weights={"capital_preservation": D("0.5")})


@pytest.mark.parametrize(
    "field_name",
    [
        "capital_preservation_ceiling",
        "max_portfolio_drawdown_ceiling",
        "max_position_size_ceiling",
        "max_sector_exposure_ceiling",
        "max_asset_exposure_ceiling",
        "max_strategy_exposure_ceiling",
        "max_correlated_exposure_ceiling",
        "max_portfolio_volatility_ceiling",
        "max_leverage_ceiling",
        "risk_budget_ceiling",
        "concentration_threshold_ceiling",
    ],
)
def test_parameters_rejects_zero_ceiling(field_name: str) -> None:
    with pytest.raises(ValueError, match=field_name):
        RiskGovernanceParameters(**{field_name: D("0")})  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "field_name",
    [
        "capital_preservation_ceiling",
        "max_portfolio_drawdown_ceiling",
        "max_position_size_ceiling",
        "max_sector_exposure_ceiling",
        "max_asset_exposure_ceiling",
        "max_strategy_exposure_ceiling",
        "max_correlated_exposure_ceiling",
        "max_portfolio_volatility_ceiling",
        "max_leverage_ceiling",
        "risk_budget_ceiling",
        "concentration_threshold_ceiling",
    ],
)
def test_parameters_rejects_ceiling_above_one(field_name: str) -> None:
    with pytest.raises(ValueError, match=field_name):
        RiskGovernanceParameters(**{field_name: D("1.5")})  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "field_name", ["cash_reserve_requirement_floor", "liquidity_requirement_floor"]
)
def test_parameters_rejects_negative_floor(field_name: str) -> None:
    with pytest.raises(ValueError, match=field_name):
        RiskGovernanceParameters(**{field_name: D("-0.1")})  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "field_name", ["cash_reserve_requirement_floor", "liquidity_requirement_floor"]
)
def test_parameters_rejects_floor_above_one(field_name: str) -> None:
    with pytest.raises(ValueError, match=field_name):
        RiskGovernanceParameters(**{field_name: D("1.5")})  # type: ignore[arg-type]


def test_parameters_rejects_rejection_floor_above_approval_floor() -> None:
    with pytest.raises(ValueError, match="rejection_score_floor"):
        RiskGovernanceParameters(
            approval_score_floor=D("0.3"), rejection_score_floor=D("0.5")
        )


def test_parameters_accepts_valid_custom_configuration() -> None:
    params = RiskGovernanceParameters(
        approval_score_floor=D("0.8"), rejection_score_floor=D("0.2")
    )
    assert params.approval_score_floor == D("0.8")


def test_known_risk_assessment_dimensions_matches_default_weight_keys() -> None:
    assert (
        set(default_risk_governance_parameters().assessment_weights)
        == KNOWN_RISK_ASSESSMENT_DIMENSIONS
    )


def test_known_risk_constraint_types_has_thirteen_members() -> None:
    assert len(KNOWN_RISK_CONSTRAINT_TYPES) == 13


# --- compute_largest_allocation_weight -------------------------------------------------


def test_largest_allocation_weight_empty_returns_zero() -> None:
    assert compute_largest_allocation_weight([]) == D(0)


def test_largest_allocation_weight_picks_the_maximum() -> None:
    allocations = [
        _allocation(opportunity_id="a", normalized_weight=D("0.3")),
        _allocation(opportunity_id="b", normalized_weight=D("0.7")),
    ]
    assert compute_largest_allocation_weight(allocations) == D("0.7")


# --- compute_base_assessment_scores -------------------------------------------------


def test_base_assessment_scores_worked_example() -> None:
    allocations = [
        _allocation(
            opportunity_id="a",
            normalized_weight=D("0.5"),
            diversification_score=D("0.4"),
            exposure_headroom_score=D("0.6"),
            statistical_stability=D("0.7"),
            regime_compatibility=D("0.9"),
        ),
        _allocation(
            opportunity_id="b",
            normalized_weight=D("0.5"),
            diversification_score=D("0.8"),
            exposure_headroom_score=D("0.4"),
            statistical_stability=D("0.3"),
            regime_compatibility=D("0.1"),
        ),
    ]
    snapshot = _snapshot(
        total_allocated_weight=D("1.0"),
        cash_reserve_weight=D("0"),
        concentration_index=D("0.5"),
        exposure_by_asset={"metal": D("0.5"), "index": D("0.5")},
        exposure_by_sector={"energy": D("1.0")},
        exposure_by_strategy={"s1": D("1.0")},
    )
    scores = compute_base_assessment_scores(allocations=allocations, snapshot=snapshot)
    assert scores["capital_preservation"] == D("0.5")
    assert scores["diversification"] == D("0.6")
    assert scores["liquidity"] == D("0.5")
    assert scores["exposure"] == D("0")
    assert scores["concentration"] == D("0.5")
    assert scores["leverage"] == D("1")
    assert scores["volatility"] == D("0.5")
    assert scores["portfolio_stability"] == D("0.5")


def test_base_assessment_scores_empty_allocations_all_zero_except_leverage() -> None:
    scores = compute_base_assessment_scores(allocations=[], snapshot=None)
    assert scores["capital_preservation"] == D("1")
    assert scores["diversification"] == D("0")
    assert scores["liquidity"] == D("0")
    assert scores["exposure"] == D("1")
    assert scores["concentration"] == D("1")
    assert scores["leverage"] == D("1")
    assert scores["volatility"] == D("0")
    assert scores["portfolio_stability"] == D("0")


def test_base_assessment_scores_none_snapshot_falls_back_to_summed_weight() -> None:
    allocations = [
        _allocation(
            opportunity_id="a", normalized_weight=D("0.5"), statistical_stability=D("1")
        )
    ]
    scores = compute_base_assessment_scores(allocations=allocations, snapshot=None)
    assert scores["volatility"] == D("1")


def test_base_assessment_scores_missing_component_defaults_to_zero() -> None:
    allocation = Allocation(
        allocation_id="a-alloc",
        allocation_set_id="set-1",
        opportunity_id="a",
        edge_id="a-edge",
        rank=1,
        allocation_score=D("0.5"),
        recommended_weight=D("0.5"),
        normalized_weight=D("0.5"),
        components={},
        supporting_explanation_id=None,
        created_at=_NOW,
    )
    snapshot = _snapshot(
        total_allocated_weight=D("0.5"),
        cash_reserve_weight=D("0.5"),
        concentration_index=D("0.25"),
    )
    scores = compute_base_assessment_scores(allocations=[allocation], snapshot=snapshot)
    assert scores["diversification"] == D("0")
    assert scores["liquidity"] == D("0")
    assert scores["volatility"] == D("0")
    assert scores["portfolio_stability"] == D("0")


def test_base_assessment_scores_exposure_uses_max_across_all_bucket_types() -> None:
    allocations = [
        _allocation(opportunity_id="a", normalized_weight=D("0.5")),
    ]
    snapshot = _snapshot(
        total_allocated_weight=D("0.5"),
        cash_reserve_weight=D("0.5"),
        concentration_index=D("0.25"),
        exposure_by_asset={"metal": D("0.2")},
        exposure_by_sector={"energy": D("0.5")},
        exposure_by_strategy={"s1": D("0.3")},
    )
    scores = compute_base_assessment_scores(allocations=allocations, snapshot=snapshot)
    assert scores["exposure"] == D("1") - D("0.5")


# --- compute_constraint_compliance_score -------------------------------------------------


def test_constraint_compliance_vacuous_when_no_constraints() -> None:
    assert compute_constraint_compliance_score(breached_count=0, total_count=0) == D(1)


def test_constraint_compliance_all_compliant() -> None:
    assert compute_constraint_compliance_score(breached_count=0, total_count=13) == D(1)


def test_constraint_compliance_all_breached() -> None:
    assert compute_constraint_compliance_score(breached_count=13, total_count=13) == D(
        0
    )


def test_constraint_compliance_partial() -> None:
    assert compute_constraint_compliance_score(breached_count=3, total_count=12) == D(
        "0.75"
    )


# --- compute_overall_governance_score -------------------------------------------------


def test_overall_governance_score_all_dimensions_at_one_yields_one() -> None:
    params = default_risk_governance_parameters()
    assessments = {name: D(1) for name in params.assessment_weights}
    assert compute_overall_governance_score(
        assessments=assessments, parameters=params
    ) == D(1)


def test_overall_governance_score_all_dimensions_at_zero_yields_zero() -> None:
    params = default_risk_governance_parameters()
    assessments = {name: D(0) for name in params.assessment_weights}
    assert compute_overall_governance_score(
        assessments=assessments, parameters=params
    ) == D(0)


def test_overall_governance_score_respects_custom_weights() -> None:
    params = RiskGovernanceParameters(assessment_weights={"capital_preservation": D(1)})
    assessments = {"capital_preservation": D("0.7"), "diversification": D("0.2")}
    assert compute_overall_governance_score(
        assessments=assessments, parameters=params
    ) == D("0.7")


def test_overall_governance_score_ignores_assessment_not_in_weights() -> None:
    params = RiskGovernanceParameters(assessment_weights={"capital_preservation": D(1)})
    assessments = {"capital_preservation": D("0.5"), "some_future_dimension": D("0.9")}
    assert compute_overall_governance_score(
        assessments=assessments, parameters=params
    ) == D("0.5")
