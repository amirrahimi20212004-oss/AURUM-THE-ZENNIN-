"""The Edge Health Engine (`docs/73` §7, ADR-0057) -- the four states,
the ordered rule cascade that chooses between them, and the explicit
supporting evidence every assessment carries."""

from decimal import Decimal

import pytest

from aurum_core.edge_intelligence.decay import DecayReport, DecaySignal, detect_decay
from aurum_core.edge_intelligence.health import (
    ALL_EDGE_HEALTH_STATES,
    EdgeHealthAssessment,
    assess_edge_health,
)
from aurum_core.edge_intelligence.identifiers import derive_assessment_id
from aurum_core.edge_intelligence.measurement import measure_edge
from support.edge_intelligence_fixtures import D, make_series

_HEALTHY = ["2", "-1"] * 12
_LOSING = ["-2", "-1"] * 12
_DECLINING = ["3"] * 12 + ["-2"] * 12

_CONDITION_NAMES = [
    "negative_expectancy",
    "unstable",
    "rolling_deterioration",
    "confidence_degraded",
    "regime_shifted",
    "insufficient_sample",
    "multiple_decay_signals",
]


def _decay(**overrides: object) -> DecayReport:
    """A decay report with every signal explicitly set, so a health test
    controls exactly one variable at a time."""
    detected = {
        kind: bool(overrides.get(kind, False))
        for kind in (
            "rolling_performance_deterioration",
            "confidence_degradation",
            "feature_drift",
            "regime_shift",
            "significance_loss",
        )
    }
    signals = tuple(
        DecaySignal(kind=kind, detected=value, evidence=f"{kind}={value}")  # type: ignore[arg-type]
        for kind, value in detected.items()
    )
    return DecayReport(
        edge_id="edge-1",
        signals=signals,
        detected_count=sum(1 for v in detected.values() if v),
    )


def _assess(
    values: list[str] | None = None, **decay_overrides: object
) -> EdgeHealthAssessment:
    measurement = measure_edge(
        make_series(values if values is not None else _HEALTHY),
        edge_id="edge-1",
        window_start="a",
        window_end="b",
    )
    return assess_edge_health(measurement=measurement, decay=_decay(**decay_overrides))


# --- the four states ---------------------------------------------------------------


def test_there_are_exactly_four_states() -> None:
    assert {"improving", "stable", "weakening", "broken"} == ALL_EDGE_HEALTH_STATES


def test_negative_expectancy_is_broken() -> None:
    assert _assess(_LOSING).state == "broken"


def test_negative_expectancy_rule_wins_over_everything() -> None:
    """Ordered cascade: a losing edge is broken even if nothing else
    fired."""
    assessment = _assess(_LOSING)
    assert assessment.deciding_rule.startswith("negative_expectancy")


def test_three_decay_signals_are_broken() -> None:
    assessment = _assess(
        rolling_performance_deterioration=True,
        confidence_degradation=True,
        regime_shift=True,
    )
    assert assessment.state == "broken"


def test_two_decay_signals_are_not_broken() -> None:
    assessment = _assess(rolling_performance_deterioration=True, regime_shift=True)
    assert assessment.state == "weakening"


def test_rolling_deterioration_alone_is_weakening() -> None:
    assert _assess(rolling_performance_deterioration=True).state == "weakening"


def test_confidence_degradation_alone_is_weakening() -> None:
    assert _assess(confidence_degradation=True).state == "weakening"


def test_regime_shift_alone_is_weakening() -> None:
    assert _assess(regime_shift=True).state == "weakening"


def test_clean_edge_is_improving() -> None:
    assert _assess().state == "improving"


def test_thin_sample_is_stable_not_improving() -> None:
    """Improvement cannot be claimed on a sample too thin to support it
    -- otherwise a four-trade edge would read `improving` at full
    agreement."""
    assessment = _assess(["2", "-1"], significance_loss=True)
    assert assessment.state == "stable"
    assert assessment.deciding_rule.startswith("insufficient_sample")


def test_thin_sample_does_not_claim_full_agreement() -> None:
    assessment = _assess(["2", "-1"], significance_loss=True)
    assert assessment.confidence < D("1")


# --- conditions and evidence -------------------------------------------------------


def test_seven_conditions_are_checked() -> None:
    assert len(_assess().conditions) == 7


@pytest.mark.parametrize("name", _CONDITION_NAMES)
def test_condition_is_checked(name: str) -> None:
    assert name in {c.name for c in _assess().conditions}


def test_condition_order_is_fixed() -> None:
    assert [c.name for c in _assess().conditions] == _CONDITION_NAMES


@pytest.mark.parametrize("name", _CONDITION_NAMES)
def test_every_condition_carries_evidence(name: str) -> None:
    condition = next(c for c in _assess().conditions if c.name == name)
    assert condition.evidence


def test_supporting_evidence_lists_the_holding_conditions() -> None:
    assessment = _assess(rolling_performance_deterioration=True)
    holding = [c.evidence for c in assessment.conditions if c.holds]
    assert list(assessment.supporting_evidence) == holding


def test_supporting_evidence_is_never_empty() -> None:
    """A clean edge still explains itself -- with the conditions it
    checked and found clear."""
    assert _assess().supporting_evidence


def test_deciding_rule_is_always_populated() -> None:
    assert _assess().deciding_rule


# --- confidence --------------------------------------------------------------------


def test_confidence_is_a_fraction_of_the_conditions() -> None:
    assessment = _assess()
    assert D("0") <= assessment.confidence <= D("1")


def test_clean_edge_has_full_agreement() -> None:
    assert _assess().confidence == D("1")


def test_confidence_is_decimal_not_float() -> None:
    assert isinstance(_assess().confidence, Decimal)


def test_confidence_counts_agreement_with_an_adverse_state() -> None:
    """For an adverse state, agreement means the condition holds."""
    assessment = _assess(
        rolling_performance_deterioration=True,
        confidence_degradation=True,
        regime_shift=True,
    )
    holding = sum(1 for c in assessment.conditions if c.holds)
    assert assessment.confidence == Decimal(holding) / Decimal(
        len(assessment.conditions)
    )


# --- identity and determinism ------------------------------------------------------


def test_assessment_id_is_derived() -> None:
    assessment = _assess()
    assert assessment.assessment_id == derive_assessment_id(
        edge_id="edge-1", measurement_id=assessment.measurement_id
    )


def test_assessment_id_is_deterministic() -> None:
    assert _assess().assessment_id == _assess().assessment_id


def test_assessment_is_deterministic() -> None:
    assert _assess() == _assess()


def test_assessment_is_frozen() -> None:
    assessment = _assess()
    with pytest.raises(AttributeError):
        assessment.state = "broken"  # type: ignore[misc]


def test_assessment_echoes_its_measurement() -> None:
    assessment = _assess()
    assert assessment.edge_id == "edge-1"
    assert assessment.measurement_id


def test_assessment_never_raises_on_an_empty_series() -> None:
    """ "Not enough data" is a legitimate health finding, not an error."""
    measurement = measure_edge((), edge_id="e", window_start="a", window_end="b")
    observations = make_series([])
    assessment = assess_edge_health(
        measurement=measurement,
        decay=detect_decay(observations, edge_id="e", current_confidence=None),
    )
    assert assessment.state in ALL_EDGE_HEALTH_STATES


@pytest.mark.parametrize(
    ("deterioration", "degradation", "shift", "expected"),
    [
        (False, False, False, "improving"),
        (True, False, False, "weakening"),
        (False, True, False, "weakening"),
        (False, False, True, "weakening"),
        (True, True, False, "weakening"),
        (True, False, True, "weakening"),
        (False, True, True, "weakening"),
        (True, True, True, "broken"),
    ],
)
def test_signal_combination_cross_product(
    deterioration: bool, degradation: bool, shift: bool, expected: str
) -> None:
    """The full three-signal truth table -- the cascade's behaviour is
    fully enumerated rather than sampled."""
    assessment = _assess(
        rolling_performance_deterioration=deterioration,
        confidence_degradation=degradation,
        regime_shift=shift,
    )
    assert assessment.state == expected
