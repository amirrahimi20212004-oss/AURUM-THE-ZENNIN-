"""`research_scheduler.priorities` tests -- pure, no database required."""

from decimal import Decimal

from aurum_core.research_scheduler.priorities import (
    PriorityFactors,
    PriorityWeights,
    compute_effective_priority,
)


def _factors(**overrides: object) -> PriorityFactors:
    base: dict[str, object] = {
        "manual_priority": Decimal("50"),
        "research_freshness_days": Decimal("0"),
        "time_since_last_execution_days": None,
    }
    base.update(overrides)
    return PriorityFactors(**base)  # type: ignore[arg-type]


def test_manual_priority_alone_scales_by_manual_weight() -> None:
    weights = PriorityWeights(
        manual_weight=Decimal("2"),
        freshness_weight=Decimal("0"),
        staleness_weight=Decimal("0"),
        edge_decay_bonus=Decimal("0"),
        regime_change_bonus=Decimal("0"),
    )
    score = compute_effective_priority(
        _factors(manual_priority=Decimal("10")), weights=weights
    )
    assert score == Decimal("20")


def test_freshness_weight_applies_only_to_freshness_days() -> None:
    weights = PriorityWeights(
        manual_weight=Decimal("0"),
        freshness_weight=Decimal("3"),
        staleness_weight=Decimal("0"),
        edge_decay_bonus=Decimal("0"),
        regime_change_bonus=Decimal("0"),
    )
    score = compute_effective_priority(
        _factors(research_freshness_days=Decimal("4")), weights=weights
    )
    assert score == Decimal("12")


def test_staleness_ignored_when_never_executed() -> None:
    weights = PriorityWeights(
        manual_weight=Decimal("0"),
        freshness_weight=Decimal("0"),
        staleness_weight=Decimal("99"),
        edge_decay_bonus=Decimal("0"),
        regime_change_bonus=Decimal("0"),
    )
    score = compute_effective_priority(
        _factors(time_since_last_execution_days=None), weights=weights
    )
    assert score == Decimal("0")


def test_staleness_weight_applies_when_present() -> None:
    weights = PriorityWeights(
        manual_weight=Decimal("0"),
        freshness_weight=Decimal("0"),
        staleness_weight=Decimal("2"),
        edge_decay_bonus=Decimal("0"),
        regime_change_bonus=Decimal("0"),
    )
    score = compute_effective_priority(
        _factors(time_since_last_execution_days=Decimal("5")), weights=weights
    )
    assert score == Decimal("10")


def test_edge_decay_bonus_applies_only_when_detected() -> None:
    weights = PriorityWeights(
        manual_weight=Decimal("0"),
        freshness_weight=Decimal("0"),
        staleness_weight=Decimal("0"),
        edge_decay_bonus=Decimal("50"),
        regime_change_bonus=Decimal("0"),
    )
    assert compute_effective_priority(
        _factors(edge_decay_detected=True), weights=weights
    ) == Decimal("50")
    assert compute_effective_priority(
        _factors(edge_decay_detected=False), weights=weights
    ) == Decimal("0")


def test_regime_change_bonus_applies_only_when_changed() -> None:
    weights = PriorityWeights(
        manual_weight=Decimal("0"),
        freshness_weight=Decimal("0"),
        staleness_weight=Decimal("0"),
        edge_decay_bonus=Decimal("0"),
        regime_change_bonus=Decimal("30"),
    )
    assert compute_effective_priority(
        _factors(regime_changed=True), weights=weights
    ) == Decimal("30")
    assert compute_effective_priority(
        _factors(regime_changed=False), weights=weights
    ) == Decimal("0")


def test_default_weights_combine_every_factor() -> None:
    score = compute_effective_priority(
        _factors(
            manual_priority=Decimal("10"),
            research_freshness_days=Decimal("2"),
            time_since_last_execution_days=Decimal("4"),
            edge_decay_detected=True,
            regime_changed=True,
        )
    )
    weights = PriorityWeights()
    expected = (
        weights.manual_weight * Decimal("10")
        + weights.freshness_weight * Decimal("2")
        + weights.staleness_weight * Decimal("4")
        + weights.edge_decay_bonus
        + weights.regime_change_bonus
    )
    assert score == expected
