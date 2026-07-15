"""`probability.models` validation tests. Pure functions — no database
required."""

from decimal import Decimal

import pytest

from aurum_core.probability.models import BetaPosterior, ConfidenceInterval

# --- BetaPosterior ----------------------------------------------------------------


def test_beta_posterior_accepts_positive_alpha_beta() -> None:
    posterior = BetaPosterior(alpha=Decimal("1"), beta=Decimal("1"))
    assert posterior.alpha == Decimal("1")
    assert posterior.beta == Decimal("1")


def test_beta_posterior_rejects_zero_alpha() -> None:
    with pytest.raises(ValueError, match="alpha"):
        BetaPosterior(alpha=Decimal("0"), beta=Decimal("1"))


def test_beta_posterior_rejects_zero_beta() -> None:
    with pytest.raises(ValueError, match="alpha"):
        BetaPosterior(alpha=Decimal("1"), beta=Decimal("0"))


def test_beta_posterior_rejects_negative_alpha() -> None:
    with pytest.raises(ValueError, match="alpha"):
        BetaPosterior(alpha=Decimal("-1"), beta=Decimal("1"))


# --- ConfidenceInterval -------------------------------------------------------------


def test_confidence_interval_accepts_valid_bounds() -> None:
    interval = ConfidenceInterval(
        lower=Decimal("0.2"), upper=Decimal("0.8"), confidence_level=Decimal("0.95")
    )
    assert interval.width == Decimal("0.6")


def test_confidence_interval_rejects_lower_greater_than_upper() -> None:
    with pytest.raises(ValueError, match="lower"):
        ConfidenceInterval(
            lower=Decimal("0.8"), upper=Decimal("0.2"), confidence_level=Decimal("0.95")
        )


def test_confidence_interval_rejects_lower_below_zero() -> None:
    with pytest.raises(ValueError, match="lower"):
        ConfidenceInterval(
            lower=Decimal("-0.1"),
            upper=Decimal("0.5"),
            confidence_level=Decimal("0.95"),
        )


def test_confidence_interval_rejects_upper_above_one() -> None:
    with pytest.raises(ValueError, match="lower"):
        ConfidenceInterval(
            lower=Decimal("0.5"), upper=Decimal("1.1"), confidence_level=Decimal("0.95")
        )


def test_confidence_interval_rejects_confidence_level_out_of_range() -> None:
    with pytest.raises(ValueError, match="confidence_level"):
        ConfidenceInterval(
            lower=Decimal("0.2"), upper=Decimal("0.8"), confidence_level=Decimal("1.0")
        )


def test_confidence_interval_rejects_zero_confidence_level() -> None:
    with pytest.raises(ValueError, match="confidence_level"):
        ConfidenceInterval(
            lower=Decimal("0.2"), upper=Decimal("0.8"), confidence_level=Decimal("0")
        )


def test_confidence_interval_width_is_zero_for_degenerate_interval() -> None:
    interval = ConfidenceInterval(
        lower=Decimal("0.5"), upper=Decimal("0.5"), confidence_level=Decimal("0.95")
    )
    assert interval.width == Decimal("0")
