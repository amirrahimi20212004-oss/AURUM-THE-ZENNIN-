"""`behavioural_finance.classification` tests -- pure, no database
required.
"""

from decimal import Decimal

import pytest

from aurum_core.behavioural_finance.classification import (
    KNOWN_BEHAVIOURAL_CATEGORIES,
    validate_confidence_score,
)


def test_all_twelve_behavioural_categories_registered() -> None:
    assert {
        "herd_behaviour",
        "panic_selling",
        "panic_buying",
        "momentum_chasing",
        "mean_reversion_behaviour",
        "disposition_effect",
        "anchoring",
        "overreaction",
        "underreaction",
        "loss_aversion",
        "fear",
        "greed",
    } == KNOWN_BEHAVIOURAL_CATEGORIES


def test_known_categories_is_a_documentation_only_set_not_a_gate() -> None:
    """`observation_type` is never validated against this set -- it is a
    plain, open `str` field (ADR-0033 Context)."""
    assert "not_a_known_category" not in KNOWN_BEHAVIOURAL_CATEGORIES


@pytest.mark.parametrize(
    "confidence_score",
    [Decimal("0"), Decimal("0.5"), Decimal("1")],
)
def test_validate_confidence_score_accepts_in_range_values(
    confidence_score: Decimal,
) -> None:
    validate_confidence_score(confidence_score)


@pytest.mark.parametrize(
    "confidence_score",
    [Decimal("-0.01"), Decimal("1.01"), Decimal("-1"), Decimal("2")],
)
def test_validate_confidence_score_rejects_out_of_range_values(
    confidence_score: Decimal,
) -> None:
    with pytest.raises(ValueError, match="confidence_score"):
        validate_confidence_score(confidence_score)
