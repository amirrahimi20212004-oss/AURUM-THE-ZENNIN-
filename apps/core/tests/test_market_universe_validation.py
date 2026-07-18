"""`market_universe.validation` tests -- pure, no database required."""

from decimal import Decimal

import pytest

from aurum_core.market_universe.validation import (
    validate_confidence_score,
    validate_half_life,
    validate_stability_score,
)


@pytest.mark.parametrize(
    "confidence_score", [Decimal("0"), Decimal("0.5"), Decimal("1")]
)
def test_validate_confidence_score_accepts_in_range_values(
    confidence_score: Decimal,
) -> None:
    validate_confidence_score(confidence_score)


@pytest.mark.parametrize(
    "confidence_score", [Decimal("-0.01"), Decimal("1.01"), Decimal("-1"), Decimal("2")]
)
def test_validate_confidence_score_rejects_out_of_range_values(
    confidence_score: Decimal,
) -> None:
    with pytest.raises(ValueError, match="confidence_score"):
        validate_confidence_score(confidence_score)


@pytest.mark.parametrize(
    "stability_score", [Decimal("0"), Decimal("0.5"), Decimal("1")]
)
def test_validate_stability_score_accepts_in_range_values(
    stability_score: Decimal,
) -> None:
    validate_stability_score(stability_score)


@pytest.mark.parametrize(
    "stability_score", [Decimal("-0.01"), Decimal("1.01"), Decimal("-1"), Decimal("2")]
)
def test_validate_stability_score_rejects_out_of_range_values(
    stability_score: Decimal,
) -> None:
    with pytest.raises(ValueError, match="stability_score"):
        validate_stability_score(stability_score)


@pytest.mark.parametrize("half_life", [Decimal("0.01"), Decimal("1"), Decimal("365")])
def test_validate_half_life_accepts_positive_values(half_life: Decimal) -> None:
    validate_half_life(half_life)


@pytest.mark.parametrize("half_life", [Decimal("0"), Decimal("-1"), Decimal("-0.5")])
def test_validate_half_life_rejects_non_positive_values(half_life: Decimal) -> None:
    with pytest.raises(ValueError, match="half_life"):
        validate_half_life(half_life)
