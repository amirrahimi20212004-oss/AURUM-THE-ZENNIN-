"""Edge Decay Detection (`docs/73` §8, ADR-0057).

The load-bearing property, checked here and again structurally in
`test_edge_intelligence_regression.py`, is that this engine **produces
evidence and never acts**: no signal, and no combination of signals,
causes anything to be written."""

import pytest

from aurum_core.edge_intelligence.decay import (
    ALL_DECAY_SIGNAL_KINDS,
    DecayReport,
    detect_confidence_degradation,
    detect_decay,
    detect_feature_drift,
    detect_regime_shift,
    detect_rolling_performance_deterioration,
    detect_significance_loss,
    summarise_win_rate_change,
    whole_sample_expectancy,
)
from support.edge_intelligence_fixtures import D, make_observation, make_series

_DECLINING = ["3"] * 8 + ["-2"] * 8
_IMPROVING = ["-2"] * 8 + ["3"] * 8
_FLAT = ["1"] * 24


def _report(**kwargs: object) -> DecayReport:
    observations = kwargs.pop("observations", make_series(_FLAT))
    return detect_decay(
        observations,  # type: ignore[arg-type]
        edge_id=str(kwargs.pop("edge_id", "edge-1")),
        current_confidence=kwargs.pop("current_confidence", D("0.9")),  # type: ignore[arg-type]
        **kwargs,  # type: ignore[arg-type]
    )


# --- the five signals --------------------------------------------------------------


def test_there_are_exactly_five_signal_kinds() -> None:
    assert len(ALL_DECAY_SIGNAL_KINDS) == 5


@pytest.mark.parametrize("kind", ALL_DECAY_SIGNAL_KINDS)
def test_every_signal_is_always_emitted(kind: str) -> None:
    """All five appear whether detected or not, so two reports are
    always structurally comparable."""
    assert kind in {s.kind for s in _report().signals}


def test_signal_order_is_fixed() -> None:
    assert tuple(s.kind for s in _report().signals) == ALL_DECAY_SIGNAL_KINDS


def test_detected_count_matches_the_signals() -> None:
    report = _report()
    assert report.detected_count == sum(1 for s in report.signals if s.detected)


@pytest.mark.parametrize("kind", ALL_DECAY_SIGNAL_KINDS)
def test_every_signal_carries_evidence(kind: str) -> None:
    signal = next(s for s in _report().signals if s.kind == kind)
    assert signal.evidence


# --- rolling performance deterioration ---------------------------------------------


def test_declining_series_is_detected() -> None:
    signal = detect_rolling_performance_deterioration(make_series(_DECLINING))
    assert signal.detected


def test_improving_series_is_not_detected() -> None:
    signal = detect_rolling_performance_deterioration(make_series(_IMPROVING))
    assert not signal.detected


def test_flat_series_is_not_detected() -> None:
    signal = detect_rolling_performance_deterioration(make_series(_FLAT))
    assert not signal.detected


def test_deterioration_reports_both_folds() -> None:
    signal = detect_rolling_performance_deterioration(make_series(_DECLINING))
    assert signal.observed_value is not None
    assert signal.reference_value is not None
    assert signal.observed_value < signal.reference_value


def test_deterioration_not_claimed_on_an_empty_series() -> None:
    signal = detect_rolling_performance_deterioration(())
    assert not signal.detected
    assert "Insufficient" in signal.evidence


# --- confidence degradation --------------------------------------------------------


@pytest.mark.parametrize("confidence", ["0", "0.1", "0.49"])
def test_low_confidence_is_degraded(confidence: str) -> None:
    assert detect_confidence_degradation(current_confidence=D(confidence)).detected


@pytest.mark.parametrize("confidence", ["0.5", "0.51", "0.9", "1"])
def test_adequate_confidence_is_not_degraded(confidence: str) -> None:
    assert not detect_confidence_degradation(current_confidence=D(confidence)).detected


def test_missing_confidence_is_not_degraded() -> None:
    """Absence of a score is not evidence of degradation."""
    signal = detect_confidence_degradation(current_confidence=None)
    assert not signal.detected
    assert "No confidence score" in signal.evidence


def test_confidence_signal_reports_the_floor() -> None:
    signal = detect_confidence_degradation(current_confidence=D("0.2"))
    assert signal.reference_value == D("0.5")


# --- feature drift -----------------------------------------------------------------


def test_drift_detected_when_setups_change() -> None:
    observations = make_series(["1"] * 5, setup_type="setup-b")
    signal = detect_feature_drift(observations, baseline_conditions=("setup-a",))
    assert signal.detected


def test_drift_not_detected_when_setups_match() -> None:
    observations = make_series(["1"] * 5, setup_type="setup-a")
    signal = detect_feature_drift(observations, baseline_conditions=("setup-a",))
    assert not signal.detected


def test_drift_not_claimed_without_a_baseline() -> None:
    """No baseline means drift cannot be assessed -- and silence is not
    evidence of stability."""
    signal = detect_feature_drift(make_series(["1"] * 5), baseline_conditions=())
    assert not signal.detected
    assert "cannot be assessed" in signal.evidence


def test_drift_baseline_order_does_not_matter() -> None:
    observations = make_series(["1"] * 5)
    forward = detect_feature_drift(observations, baseline_conditions=("a", "b"))
    backward = detect_feature_drift(observations, baseline_conditions=("b", "a"))
    assert forward == backward


def test_drift_ignores_unresolved_observations() -> None:
    observations = (make_observation(r_multiple=None, index=0, setup_type="ghost"),)
    signal = detect_feature_drift(observations, baseline_conditions=("setup-a",))
    assert "ghost" not in signal.evidence


# --- regime shift ------------------------------------------------------------------


def test_regime_shift_detected() -> None:
    signal = detect_regime_shift(previous_regime="trending", current_regime="ranging")
    assert signal.detected


def test_regime_shift_not_detected_when_unchanged() -> None:
    signal = detect_regime_shift(previous_regime="trending", current_regime="trending")
    assert not signal.detected


@pytest.mark.parametrize(
    ("previous", "current"), [(None, "a"), ("a", None), (None, None)]
)
def test_regime_shift_not_claimed_on_incomplete_context(
    previous: str | None, current: str | None
) -> None:
    signal = detect_regime_shift(previous_regime=previous, current_regime=current)
    assert not signal.detected
    assert "not evidence of stability" in signal.evidence


# --- significance loss -------------------------------------------------------------


@pytest.mark.parametrize("count", [0, 1, 10, 19])
def test_thin_sample_loses_significance(count: int) -> None:
    assert detect_significance_loss(resolved_count=count).detected


@pytest.mark.parametrize("count", [20, 21, 100])
def test_adequate_sample_retains_significance(count: int) -> None:
    assert not detect_significance_loss(resolved_count=count).detected


def test_significance_signal_reports_both_counts() -> None:
    signal = detect_significance_loss(resolved_count=7)
    assert signal.observed_value == D("7")
    assert signal.reference_value == D("20")


def test_significance_evidence_says_no_test_was_performed() -> None:
    """The signal fires on sample inadequacy and says exactly that -- no
    distributional test is claimed."""
    signal = detect_significance_loss(resolved_count=3)
    assert "before significance may be claimed" in signal.evidence


# --- the combined report -----------------------------------------------------------


def test_report_carries_the_edge_id() -> None:
    assert _report(edge_id="edge-9").edge_id == "edge-9"


def test_report_is_deterministic() -> None:
    observations = make_series(_DECLINING)
    assert _report(observations=observations) == _report(observations=observations)


def test_report_is_frozen() -> None:
    report = _report()
    with pytest.raises(AttributeError):
        report.edge_id = "other"  # type: ignore[misc]


def test_healthy_edge_fires_no_signals() -> None:
    report = _report(
        observations=make_series(_FLAT),
        current_confidence=D("0.9"),
        previous_regime="trending",
        current_regime="trending",
    )
    assert report.detected_count == 0


def test_deteriorating_edge_fires_several_signals() -> None:
    report = _report(
        observations=make_series(_DECLINING),
        current_confidence=D("0.1"),
        previous_regime="trending",
        current_regime="ranging",
    )
    assert report.detected_count >= 3


def test_report_never_mutates_its_observations() -> None:
    observations = make_series(_DECLINING)
    before = tuple(observations)
    _report(observations=observations)
    assert tuple(observations) == before


# --- helpers -----------------------------------------------------------------------


def test_summarise_win_rate_change_reports_both_folds() -> None:
    earliest, latest = summarise_win_rate_change(make_series(_DECLINING))
    assert earliest is not None and latest is not None
    assert latest < earliest


def test_summarise_win_rate_change_is_none_for_a_thin_series() -> None:
    assert summarise_win_rate_change(()) == (None, None)


def test_whole_sample_expectancy_matches_the_shipped_computation() -> None:
    from aurum_core.edge.metrics import compute_expectancy

    observations = make_series(_DECLINING)
    assert whole_sample_expectancy(observations) == compute_expectancy(
        list(observations)
    )
