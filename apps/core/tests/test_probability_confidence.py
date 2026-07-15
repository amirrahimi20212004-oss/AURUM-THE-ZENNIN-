"""`probability.confidence` tests. Pure functions — no database required."""

from decimal import Decimal

from aurum_core.probability.bayesian import PRIOR_ALPHA, PRIOR_BETA
from aurum_core.probability.confidence import (
    DEFAULT_CONFIDENCE_LEVEL,
    compute_confidence_interval,
)
from aurum_core.probability.models import BetaPosterior


def _posterior(alpha: str, beta: str) -> BetaPosterior:
    return BetaPosterior(alpha=Decimal(alpha), beta=Decimal(beta))


# --- basic shape ----------------------------------------------------------------


def test_confidence_interval_is_clamped_to_unit_interval() -> None:
    # A near-degenerate posterior (very few observations) can push the
    # normal approximation's half-width past [0, 1] before clamping.
    interval = compute_confidence_interval(_posterior("1", "1"))
    assert Decimal("0") <= interval.lower <= interval.upper <= Decimal("1")


def test_confidence_interval_default_confidence_level() -> None:
    interval = compute_confidence_interval(_posterior("30", "20"))
    assert interval.confidence_level == DEFAULT_CONFIDENCE_LEVEL


def test_confidence_interval_contains_the_posterior_mean() -> None:
    posterior = _posterior("30", "20")
    interval = compute_confidence_interval(posterior)
    mean = posterior.alpha / (posterior.alpha + posterior.beta)
    assert interval.lower <= mean <= interval.upper


# --- narrows with sample size -----------------------------------------------------


def test_confidence_interval_narrows_as_sample_size_grows() -> None:
    small = compute_confidence_interval(_posterior("16", "15"))  # ~30 evidence
    large = compute_confidence_interval(_posterior("151", "150"))  # ~300 evidence
    assert large.width < small.width


# --- widens with poor calibration -------------------------------------------------


def test_confidence_interval_widens_with_higher_calibration_error() -> None:
    posterior = _posterior("30", "20")
    well_calibrated = compute_confidence_interval(
        posterior, calibration_error=Decimal("0.01")
    )
    poorly_calibrated = compute_confidence_interval(
        posterior, calibration_error=Decimal("0.40")
    )
    assert poorly_calibrated.width > well_calibrated.width


def test_confidence_interval_without_calibration_error_uses_raw_variance() -> None:
    posterior = _posterior("30", "20")
    no_calibration = compute_confidence_interval(posterior, calibration_error=None)
    zero_calibration_error = compute_confidence_interval(
        posterior, calibration_error=Decimal("0")
    )
    assert no_calibration.lower == zero_calibration_error.lower
    assert no_calibration.upper == zero_calibration_error.upper


def test_confidence_interval_zero_calibration_error_is_a_true_no_op() -> None:
    """`1 + 0 == 1` — a perfectly-calibrated group's interval must be
    identical to one with no calibration information at all."""
    posterior = _posterior("50", "10")
    with_zero_error = compute_confidence_interval(
        posterior, calibration_error=Decimal("0")
    )
    without_error = compute_confidence_interval(posterior, calibration_error=None)
    assert with_zero_error == without_error


# --- z / confidence_level overrides -----------------------------------------------


def test_confidence_interval_honours_custom_z_and_confidence_level() -> None:
    posterior = _posterior("30", "20")
    default_interval = compute_confidence_interval(posterior)
    wider_interval = compute_confidence_interval(
        posterior, z=Decimal("2.5758"), confidence_level=Decimal("0.99")
    )
    assert wider_interval.confidence_level == Decimal("0.99")
    assert wider_interval.width > default_interval.width


def test_confidence_interval_uniform_prior_is_centred_near_one_half() -> None:
    posterior = BetaPosterior(alpha=PRIOR_ALPHA, beta=PRIOR_BETA)
    interval = compute_confidence_interval(posterior)
    assert interval.lower < Decimal("0.5") < interval.upper
