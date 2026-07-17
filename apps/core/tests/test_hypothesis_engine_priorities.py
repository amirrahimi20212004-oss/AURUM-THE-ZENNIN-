"""`hypothesis_engine.priorities` tests -- pure, no database required."""

from decimal import Decimal

from aurum_core.hypothesis_engine.priorities import (
    PriorityFactors,
    PriorityWeights,
    compute_effective_priority,
)


def _factors(**overrides: object) -> PriorityFactors:
    base: dict[str, object] = {
        "manual_priority": Decimal("10"),
        "evidence_strength": None,
        "relationship_confidence": None,
        "research_freshness_days": Decimal("0"),
        "supporting_observation_count": 0,
    }
    base.update(overrides)
    return PriorityFactors(**base)  # type: ignore[arg-type]


def test_manual_priority_alone_scales_by_manual_weight() -> None:
    weights = PriorityWeights(
        manual_weight=Decimal("2"),
        evidence_strength_weight=Decimal("0"),
        relationship_confidence_weight=Decimal("0"),
        freshness_weight=Decimal("0"),
        observation_count_weight=Decimal("0"),
    )
    score = compute_effective_priority(
        _factors(manual_priority=Decimal("10")), weights=weights
    )
    assert score == Decimal("20")


def test_evidence_strength_ignored_when_not_supplied() -> None:
    weights = PriorityWeights(
        manual_weight=Decimal("0"),
        evidence_strength_weight=Decimal("99"),
        relationship_confidence_weight=Decimal("0"),
        freshness_weight=Decimal("0"),
        observation_count_weight=Decimal("0"),
    )
    score = compute_effective_priority(
        _factors(evidence_strength=None), weights=weights
    )
    assert score == Decimal("0")


def test_evidence_strength_applies_when_supplied() -> None:
    weights = PriorityWeights(
        manual_weight=Decimal("0"),
        evidence_strength_weight=Decimal("10"),
        relationship_confidence_weight=Decimal("0"),
        freshness_weight=Decimal("0"),
        observation_count_weight=Decimal("0"),
    )
    score = compute_effective_priority(
        _factors(evidence_strength=Decimal("0.8")), weights=weights
    )
    assert score == Decimal("8")


def test_relationship_confidence_ignored_when_not_supplied() -> None:
    weights = PriorityWeights(
        manual_weight=Decimal("0"),
        evidence_strength_weight=Decimal("0"),
        relationship_confidence_weight=Decimal("99"),
        freshness_weight=Decimal("0"),
        observation_count_weight=Decimal("0"),
    )
    score = compute_effective_priority(
        _factors(relationship_confidence=None), weights=weights
    )
    assert score == Decimal("0")


def test_relationship_confidence_applies_when_supplied() -> None:
    weights = PriorityWeights(
        manual_weight=Decimal("0"),
        evidence_strength_weight=Decimal("0"),
        relationship_confidence_weight=Decimal("10"),
        freshness_weight=Decimal("0"),
        observation_count_weight=Decimal("0"),
    )
    score = compute_effective_priority(
        _factors(relationship_confidence=Decimal("0.5")), weights=weights
    )
    assert score == Decimal("5")


def test_freshness_weight_applies_to_freshness_days() -> None:
    weights = PriorityWeights(
        manual_weight=Decimal("0"),
        evidence_strength_weight=Decimal("0"),
        relationship_confidence_weight=Decimal("0"),
        freshness_weight=Decimal("3"),
        observation_count_weight=Decimal("0"),
    )
    score = compute_effective_priority(
        _factors(research_freshness_days=Decimal("4")), weights=weights
    )
    assert score == Decimal("12")


def test_observation_count_weight_applies() -> None:
    weights = PriorityWeights(
        manual_weight=Decimal("0"),
        evidence_strength_weight=Decimal("0"),
        relationship_confidence_weight=Decimal("0"),
        freshness_weight=Decimal("0"),
        observation_count_weight=Decimal("2"),
    )
    score = compute_effective_priority(
        _factors(supporting_observation_count=5), weights=weights
    )
    assert score == Decimal("10")


def test_default_weights_combine_every_factor() -> None:
    score = compute_effective_priority(
        _factors(
            manual_priority=Decimal("10"),
            evidence_strength=Decimal("0.5"),
            relationship_confidence=Decimal("0.6"),
            research_freshness_days=Decimal("2"),
            supporting_observation_count=3,
        )
    )
    weights = PriorityWeights()
    expected = (
        weights.manual_weight * Decimal("10")
        + weights.evidence_strength_weight * Decimal("0.5")
        + weights.relationship_confidence_weight * Decimal("0.6")
        + weights.freshness_weight * Decimal("2")
        + weights.observation_count_weight * Decimal("3")
    )
    assert score == expected
