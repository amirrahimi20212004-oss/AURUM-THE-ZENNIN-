"""`strategy_evolution.classification` tests -- pure, no database
required.
"""

from decimal import Decimal

import pytest

from aurum_core.strategy_evolution.classification import validate_confidence


@pytest.mark.parametrize("confidence", [Decimal("0"), Decimal("0.5"), Decimal("1")])
def test_validate_confidence_accepts_in_range_values(confidence: Decimal) -> None:
    validate_confidence(confidence)


@pytest.mark.parametrize(
    "confidence", [Decimal("-0.01"), Decimal("1.01"), Decimal("-1"), Decimal("2")]
)
def test_validate_confidence_rejects_out_of_range_values(confidence: Decimal) -> None:
    with pytest.raises(ValueError, match="confidence"):
        validate_confidence(confidence)
