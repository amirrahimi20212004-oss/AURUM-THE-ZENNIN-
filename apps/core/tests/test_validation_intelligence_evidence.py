"""The hypothesis-to-evidence adapter (`docs/75` §4, ADR-0059) --
proves the seam converts a `CandidateHypothesis` + observations into
`research.validation_science`'s own generic `ValidationEvidenceInput`
without inventing a second statistical representation."""

import pytest

from aurum_core.validation_intelligence.evidence import build_validation_evidence
from aurum_core.validation_intelligence.identifiers import fingerprint_observations
from support.validation_intelligence_fixtures import D, make_hypothesis, make_series

_HYP = make_hypothesis()


# --- returns/labels alignment --------------------------------------------------------


def test_returns_match_supplied_magnitudes() -> None:
    observations = make_series(["1", "-1", "2"])
    bundle = build_validation_evidence(_HYP, in_sample_observations=observations)
    assert bundle.evidence.in_sample_returns == (D("1"), D("-1"), D("2"))


def test_observations_without_magnitude_are_excluded() -> None:
    """An observation with no magnitude contributes nothing -- never a
    fabricated zero."""
    observations = make_series(["1", None, "2"])
    bundle = build_validation_evidence(_HYP, in_sample_observations=observations)
    assert bundle.evidence.in_sample_returns == (D("1"), D("2"))


def test_regime_labels_align_with_returns() -> None:
    observations = (
        *make_series(["1"], regime="trending"),
        *make_series(["2"], start_index=1, regime="ranging"),
    )
    bundle = build_validation_evidence(_HYP, in_sample_observations=observations)
    assert bundle.evidence.regime_labels == ("trending", "ranging")


def test_missing_regime_becomes_unknown() -> None:
    observations = make_series(["1"], regime=None)
    bundle = build_validation_evidence(_HYP, in_sample_observations=observations)
    assert bundle.evidence.regime_labels == ("unknown",)


def test_instrument_labels_align_with_returns() -> None:
    observations = (
        *make_series(["1"], asset="BTC/USD"),
        *make_series(["2"], start_index=1, asset="ETH/USD"),
    )
    bundle = build_validation_evidence(_HYP, in_sample_observations=observations)
    assert bundle.evidence.instrument_labels == ("BTC/USD", "ETH/USD")


def test_missing_asset_becomes_unknown() -> None:
    observations = make_series(["1"], asset=None)
    bundle = build_validation_evidence(_HYP, in_sample_observations=observations)
    assert bundle.evidence.instrument_labels == ("unknown",)


def test_labels_stay_aligned_when_magnitudes_are_skipped() -> None:
    """Excluding an unmagnituded observation must exclude its label at
    the same index, not shift the remaining labels out of alignment."""
    observations = (
        *make_series(["1"], regime="trending", start_index=0),
        *make_series([None], regime="ranging", start_index=1),
        *make_series(["2"], regime="volatile", start_index=2),
    )
    bundle = build_validation_evidence(_HYP, in_sample_observations=observations)
    assert bundle.evidence.in_sample_returns == (D("1"), D("2"))
    assert bundle.evidence.regime_labels == ("trending", "volatile")


def test_out_of_sample_returns_are_separate_from_in_sample() -> None:
    in_sample = make_series(["1", "1"])
    out_of_sample = make_series(["2", "2"], start_index=2)
    bundle = build_validation_evidence(
        _HYP,
        in_sample_observations=in_sample,
        out_of_sample_observations=out_of_sample,
    )
    assert bundle.evidence.in_sample_returns == (D("1"), D("1"))
    assert bundle.evidence.out_of_sample_returns == (D("2"), D("2"))


def test_no_out_of_sample_observations_yields_empty_returns() -> None:
    bundle = build_validation_evidence(_HYP, in_sample_observations=make_series(["1"]))
    assert bundle.evidence.out_of_sample_returns == ()


# --- explicit, caller-supplied facts -------------------------------------------------


def test_parameter_values_are_never_derived() -> None:
    """Genuinely unavailable from a bare observation series -- an
    explicit, optional caller input."""
    bundle = build_validation_evidence(
        _HYP,
        in_sample_observations=make_series(["1"]),
        parameter_values=(D("1"), D("1.1")),
    )
    assert bundle.evidence.parameter_values == (D("1"), D("1.1"))


def test_parameter_values_default_to_empty() -> None:
    bundle = build_validation_evidence(_HYP, in_sample_observations=make_series(["1"]))
    assert bundle.evidence.parameter_values == ()


def test_trial_count_defaults_to_one() -> None:
    bundle = build_validation_evidence(_HYP, in_sample_observations=make_series(["1"]))
    assert bundle.evidence.trial_count == 1


@pytest.mark.parametrize("trial_count", [1, 3, 10])
def test_trial_count_is_passed_through(trial_count: int) -> None:
    bundle = build_validation_evidence(
        _HYP, in_sample_observations=make_series(["1"]), trial_count=trial_count
    )
    assert bundle.evidence.trial_count == trial_count


def test_edge_age_days_defaults_to_zero() -> None:
    bundle = build_validation_evidence(_HYP, in_sample_observations=make_series(["1"]))
    assert bundle.evidence.edge_age_days == 0


def test_health_scores_default_to_none() -> None:
    bundle = build_validation_evidence(_HYP, in_sample_observations=make_series(["1"]))
    assert bundle.evidence.baseline_health_score is None
    assert bundle.evidence.current_health_score is None


def test_health_scores_are_passed_through() -> None:
    bundle = build_validation_evidence(
        _HYP,
        in_sample_observations=make_series(["1"]),
        baseline_health_score=D("0.8"),
        current_health_score=D("0.6"),
        edge_age_days=30,
    )
    assert bundle.evidence.baseline_health_score == D("0.8")
    assert bundle.evidence.current_health_score == D("0.6")
    assert bundle.evidence.edge_age_days == 30


def test_bias_safety_flags_default_to_true() -> None:
    """This adapter does not attest to bias-safety flags -- their
    upstream default (no problem detected) is left untouched, never
    overridden by omission."""
    bundle = build_validation_evidence(_HYP, in_sample_observations=make_series(["1"]))
    assert bundle.evidence.survivorship_safe is True
    assert bundle.evidence.look_ahead_safe is True
    assert bundle.evidence.selection_safe is True
    assert bundle.evidence.optimisation_safe is True
    assert bundle.evidence.publication_safe is True


# --- walk-forward window bounds: the single source of truth ------------------------


def test_walk_forward_bounds_default_to_none() -> None:
    bundle = build_validation_evidence(_HYP, in_sample_observations=make_series(["1"]))
    assert bundle.evidence.walk_forward_start is None
    assert bundle.evidence.walk_forward_end is None


def test_walk_forward_bounds_are_passed_through() -> None:
    """This is the exact fact `bias.detect_data_leakage` reads --
    leaving it unset here while a real walk-forward window is used
    elsewhere would falsely report a critical bias purely from this
    adapter's own omission (a real bug found and fixed during
    verification)."""
    from support.validation_intelligence_fixtures import NOW

    bundle = build_validation_evidence(
        _HYP,
        in_sample_observations=make_series(["1"]),
        walk_forward_start=NOW,
        walk_forward_end=NOW,
        walk_forward_train_span_days=45,
        walk_forward_test_span_days=15,
    )
    assert bundle.evidence.walk_forward_start == NOW
    assert bundle.evidence.walk_forward_end == NOW
    assert bundle.evidence.walk_forward_train_span_days == 45
    assert bundle.evidence.walk_forward_test_span_days == 15


# --- EvidenceBundle references ------------------------------------------------------


def test_bundle_carries_the_hypothesis() -> None:
    bundle = build_validation_evidence(_HYP, in_sample_observations=make_series(["1"]))
    assert bundle.hypothesis is _HYP


def test_in_sample_references_are_sorted() -> None:
    observations = make_series(["1", "2", "3"])
    bundle = build_validation_evidence(_HYP, in_sample_observations=observations)
    assert list(bundle.in_sample_references) == sorted(bundle.in_sample_references)


def test_in_sample_references_count_matches_returns() -> None:
    observations = make_series(["1", None, "2"])
    bundle = build_validation_evidence(_HYP, in_sample_observations=observations)
    assert len(bundle.in_sample_references) == 3
    assert len(bundle.evidence.in_sample_returns) == 2


def test_out_of_sample_references_are_sorted() -> None:
    observations = make_series(["1", "2"], start_index=10)
    bundle = build_validation_evidence(
        _HYP, in_sample_observations=(), out_of_sample_observations=observations
    )
    assert list(bundle.out_of_sample_references) == sorted(
        bundle.out_of_sample_references
    )


def test_references_use_the_shared_reference_scheme() -> None:
    """The identical reference scheme `hypothesis_generation.patterns`
    uses, so the same observation is recognisable across packages."""
    observation = make_series(["1"])[0]
    bundle = build_validation_evidence(_HYP, in_sample_observations=(observation,))
    expected = f"feature:feature_a@{observation.observed_at.isoformat()}"
    assert bundle.in_sample_references == (expected,)


def test_fingerprint_of_bundle_references_is_reproducible() -> None:
    observations = make_series(["1", "2", "3"])
    first = build_validation_evidence(_HYP, in_sample_observations=observations)
    second = build_validation_evidence(_HYP, in_sample_observations=observations)
    assert fingerprint_observations(
        first.in_sample_references
    ) == fingerprint_observations(second.in_sample_references)


# --- determinism and empty inputs ---------------------------------------------------


def test_build_validation_evidence_is_deterministic() -> None:
    observations = make_series(["1", "-1"])
    first = build_validation_evidence(_HYP, in_sample_observations=observations)
    second = build_validation_evidence(_HYP, in_sample_observations=observations)
    assert first == second


def test_empty_observations_yield_empty_returns() -> None:
    bundle = build_validation_evidence(_HYP, in_sample_observations=())
    assert bundle.evidence.in_sample_returns == ()
    assert bundle.in_sample_references == ()


def test_bundle_is_frozen() -> None:
    bundle = build_validation_evidence(_HYP, in_sample_observations=make_series(["1"]))
    with pytest.raises(AttributeError):
        bundle.hypothesis = _HYP  # type: ignore[misc]
