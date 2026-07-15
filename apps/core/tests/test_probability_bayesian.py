"""`probability.bayesian` tests. Pure functions — no database required."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.edge import EdgeObservation
from aurum_core.probability.bayesian import (
    PRIOR_ALPHA,
    PRIOR_BETA,
    compute_beta_posterior,
    compute_posterior_mean,
    compute_posterior_variance,
    count_wins_and_losses,
    update_posterior,
)
from aurum_core.probability.models import BetaPosterior

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _obs(*, outcome: str, index: int) -> EdgeObservation:
    r_multiple = {
        "win": Decimal("1"),
        "loss": Decimal("-1"),
        "breakeven": Decimal("0"),
    }.get(outcome)
    return EdgeObservation(
        observation_id=f"obs-{index}",
        source_reference=f"src-{index}",
        recorded_at=_T0 + timedelta(minutes=index),
        strategy_id="s",
        setup_type="t",
        direction="long",
        session="london",
        entry_time=_T0 + timedelta(minutes=index),
        day_of_week=1,
        time_of_day_seconds=0,
        outcome=outcome,  # type: ignore[arg-type]
        r_multiple=r_multiple,
    )


def _series(outcomes: list[str]) -> list[EdgeObservation]:
    return [_obs(outcome=o, index=i) for i, o in enumerate(outcomes)]


# --- count_wins_and_losses ----------------------------------------------------


def test_count_wins_and_losses_excludes_breakeven_and_unresolved() -> None:
    observations = _series(["win", "win", "loss", "breakeven", "unresolved"])
    assert count_wins_and_losses(observations) == (2, 1)


def test_count_wins_and_losses_on_empty_list() -> None:
    assert count_wins_and_losses([]) == (0, 0)


# --- compute_beta_posterior ----------------------------------------------------


def test_compute_beta_posterior_adds_wins_losses_to_prior() -> None:
    observations = _series(["win", "win", "win", "loss"])
    posterior = compute_beta_posterior(observations)
    assert posterior.alpha == PRIOR_ALPHA + Decimal(3)
    assert posterior.beta == PRIOR_BETA + Decimal(1)


def test_compute_beta_posterior_with_no_evidence_is_just_the_prior() -> None:
    posterior = compute_beta_posterior([])
    assert posterior.alpha == PRIOR_ALPHA
    assert posterior.beta == PRIOR_BETA


def test_compute_beta_posterior_honours_custom_prior() -> None:
    observations = _series(["win"])
    posterior = compute_beta_posterior(
        observations, prior_alpha=Decimal("5"), prior_beta=Decimal("3")
    )
    assert posterior.alpha == Decimal("6")
    assert posterior.beta == Decimal("3")


# --- update_posterior (incremental updating) -----------------------------------


def test_update_posterior_adds_new_batch_onto_existing_posterior() -> None:
    prior = BetaPosterior(alpha=Decimal("2"), beta=Decimal("3"))
    updated = update_posterior(prior, _series(["win", "loss", "loss"]))
    assert updated.alpha == Decimal("3")
    assert updated.beta == Decimal("5")


def test_incremental_update_equals_single_batch_update() -> None:
    """Conjugate updating is associative: updating with two batches
    sequentially must equal updating with their concatenation in one
    call — the module docstring's own "Incremental updating" claim,
    proven directly."""
    batch_a = _series(["win", "win", "loss"])
    batch_b = _series(["win", "loss", "loss", "loss"])

    sequential = update_posterior(
        update_posterior(BetaPosterior(alpha=PRIOR_ALPHA, beta=PRIOR_BETA), batch_a),
        batch_b,
    )
    batched = compute_beta_posterior(batch_a + batch_b)

    assert sequential.alpha == batched.alpha
    assert sequential.beta == batched.beta


def test_incremental_update_is_order_independent() -> None:
    batch_a = _series(["win", "loss"])
    batch_b = _series(["win", "win", "loss"])

    a_then_b = update_posterior(
        update_posterior(BetaPosterior(alpha=PRIOR_ALPHA, beta=PRIOR_BETA), batch_a),
        batch_b,
    )
    b_then_a = update_posterior(
        update_posterior(BetaPosterior(alpha=PRIOR_ALPHA, beta=PRIOR_BETA), batch_b),
        batch_a,
    )

    assert a_then_b.alpha == b_then_a.alpha
    assert a_then_b.beta == b_then_a.beta


# --- posterior mean / variance --------------------------------------------------


def test_posterior_mean_of_uniform_prior_is_one_half() -> None:
    posterior = BetaPosterior(alpha=PRIOR_ALPHA, beta=PRIOR_BETA)
    assert compute_posterior_mean(posterior) == Decimal("0.5")


def test_posterior_mean_shifts_toward_observed_win_rate() -> None:
    posterior = compute_beta_posterior(_series(["win"] * 90 + ["loss"] * 10))
    mean = compute_posterior_mean(posterior)
    # 91/(91+11) ~= 0.892 -- close to the 0.9 observed rate, not exactly it
    # (the uniform prior still pulls it slightly toward 0.5).
    assert Decimal("0.88") < mean < Decimal("0.90")


def test_posterior_variance_shrinks_as_evidence_grows() -> None:
    small = compute_beta_posterior(_series(["win", "loss"]))
    large = compute_beta_posterior(_series(["win", "loss"] * 100))
    assert compute_posterior_variance(large) < compute_posterior_variance(small)


def test_posterior_variance_matches_closed_form_formula() -> None:
    posterior = BetaPosterior(alpha=Decimal("3"), beta=Decimal("7"))
    expected = (Decimal("3") * Decimal("7")) / ((Decimal("10") ** 2) * Decimal("11"))
    assert compute_posterior_variance(posterior) == expected


# --- BetaPosterior validation ---------------------------------------------------


def test_beta_posterior_rejects_non_positive_alpha() -> None:
    with pytest.raises(ValueError, match="alpha"):
        BetaPosterior(alpha=Decimal("0"), beta=Decimal("1"))


def test_beta_posterior_rejects_non_positive_beta() -> None:
    with pytest.raises(ValueError, match="alpha"):
        BetaPosterior(alpha=Decimal("1"), beta=Decimal("-1"))
