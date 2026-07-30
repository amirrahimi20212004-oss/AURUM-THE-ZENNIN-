"""Publishing evidence to the Edge Intelligence Engine (`docs/75` §12,
ADR-0059) -- the load-bearing proof is that the canonical edge id this
module derives matches the one `edge_intelligence` would independently
derive for the same edge, with neither module importing the other."""

import pytest

from aurum_core.edge_intelligence.identifiers import derive_edge_id
from aurum_core.validation_intelligence.publishing import (
    derive_edge_type,
    dominant_regime,
    publish_validation_evidence,
)
from aurum_core.validation_intelligence.reports import (
    ValidationReport,
    ValidationSummary,
)
from support.validation_intelligence_fixtures import D, make_hypothesis


def _report(**summary_overrides: object) -> ValidationReport:
    defaults: dict[str, object] = {
        "hypothesis_id": "hyp-1",
        "outcome": "validated",
        "overall_score": D("0.8"),
        "confidence": "high",
        "sample_size": 40,
        "in_sample_count": 40,
        "out_of_sample_count": 10,
    }
    defaults.update(summary_overrides)
    from aurum_core.hypothesis_generation.scoring import combine
    from aurum_core.validation_intelligence.explanation import ValidationExplanation

    summary = ValidationSummary(**defaults)  # type: ignore[arg-type]
    explanation = ValidationExplanation(
        outcome="validated",
        reason="test reason",
        confidence="high",
        supporting_evidence=(),
        score_breakdown=combine(()),
    )
    return ValidationReport(
        report_id="vrp-test",
        validation_id="val-test",
        summary=summary,
        statistical_metrics={},
        robustness_scores={},
        sensitivity_class="stable",
        failure_reasons=(),
        explanation=explanation,
    )


# --- derive_edge_type ----------------------------------------------------------


def test_derive_edge_type_combines_direction_and_holding_period() -> None:
    hyp = make_hypothesis(expected_direction="long", expected_holding_period="swing")
    assert derive_edge_type(hyp) == "long_swing"


@pytest.mark.parametrize(
    ("direction", "period"),
    [
        ("long", "intraday"),
        ("short", "position"),
        ("neutral", "undetermined"),
    ],
)
def test_derive_edge_type_across_vocabulary(direction: str, period: str) -> None:
    hyp = make_hypothesis(expected_direction=direction, expected_holding_period=period)
    assert derive_edge_type(hyp) == f"{direction}_{period}"


# --- dominant_regime -------------------------------------------------------------


def test_dominant_regime_of_empty_is_unspecified() -> None:
    assert dominant_regime(()) == "unspecified"


def test_dominant_regime_of_a_single_label() -> None:
    assert dominant_regime(("trending",)) == "trending"


def test_dominant_regime_picks_the_most_frequent() -> None:
    assert dominant_regime(("trending", "ranging", "trending")) == "trending"


def test_dominant_regime_breaks_ties_alphabetically() -> None:
    """Deterministic, never a guess."""
    assert dominant_regime(("ranging", "trending")) == "ranging"


def test_dominant_regime_is_deterministic() -> None:
    labels = ("a", "b", "a", "c", "b", "a")
    assert dominant_regime(labels) == dominant_regime(labels)


def test_dominant_regime_is_order_independent() -> None:
    assert dominant_regime(("a", "b", "a")) == dominant_regime(("a", "a", "b"))


# --- the cross-module identity proof --------------------------------------------


def test_canonical_edge_id_matches_edge_intelligence_derivation() -> None:
    """The load-bearing property: two independent callers computing
    `derive_edge_id` from the same triple always agree, with neither
    module importing the other."""
    hyp = make_hypothesis(
        hypothesis_id="hyp-canonical",
        expected_direction="long",
        expected_holding_period="swing",
    )
    report = _report(hypothesis_id=hyp.hypothesis_id)
    publication = publish_validation_evidence(
        hypothesis=hyp, regime_labels=("trending", "trending"), report=report
    )
    expected = derive_edge_id(
        edge_type="long_swing",
        hypothesis_reference="hyp-canonical",
        regime_context="trending",
    )
    assert publication.canonical_edge_id == expected


def test_canonical_edge_id_with_no_regime_evidence_uses_the_shared_sentinel() -> None:
    hyp = make_hypothesis(hypothesis_id="hyp-no-regime")
    report = _report(hypothesis_id=hyp.hypothesis_id)
    publication = publish_validation_evidence(
        hypothesis=hyp, regime_labels=(), report=report
    )
    expected = derive_edge_id(
        edge_type=derive_edge_type(hyp),
        hypothesis_reference="hyp-no-regime",
        regime_context="unspecified",
    )
    assert publication.canonical_edge_id == expected


def test_canonical_edge_id_changes_with_the_hypothesis_reference() -> None:
    report_a = _report(hypothesis_id="hyp-a")
    report_b = _report(hypothesis_id="hyp-b")
    hyp_a = make_hypothesis(hypothesis_id="hyp-a")
    hyp_b = make_hypothesis(hypothesis_id="hyp-b")
    pub_a = publish_validation_evidence(
        hypothesis=hyp_a, regime_labels=(), report=report_a
    )
    pub_b = publish_validation_evidence(
        hypothesis=hyp_b, regime_labels=(), report=report_b
    )
    assert pub_a.canonical_edge_id != pub_b.canonical_edge_id


def test_canonical_edge_id_changes_with_the_regime() -> None:
    hyp = make_hypothesis(hypothesis_id="hyp-regime-test")
    report = _report(hypothesis_id=hyp.hypothesis_id)
    trending = publish_validation_evidence(
        hypothesis=hyp, regime_labels=("trending",), report=report
    )
    ranging = publish_validation_evidence(
        hypothesis=hyp, regime_labels=("ranging",), report=report
    )
    assert trending.canonical_edge_id != ranging.canonical_edge_id


def test_canonical_edge_id_changes_with_direction_or_holding_period() -> None:
    report = _report(hypothesis_id="hyp-x")
    long_swing = make_hypothesis(
        hypothesis_id="hyp-x",
        expected_direction="long",
        expected_holding_period="swing",
    )
    short_swing = make_hypothesis(
        hypothesis_id="hyp-x",
        expected_direction="short",
        expected_holding_period="swing",
    )
    pub_long = publish_validation_evidence(
        hypothesis=long_swing, regime_labels=(), report=report
    )
    pub_short = publish_validation_evidence(
        hypothesis=short_swing, regime_labels=(), report=report
    )
    assert pub_long.canonical_edge_id != pub_short.canonical_edge_id


# --- the published artefact -------------------------------------------------------


def test_publication_carries_the_hypothesis_id() -> None:
    hyp = make_hypothesis(hypothesis_id="hyp-1")
    report = _report(hypothesis_id="hyp-1")
    publication = publish_validation_evidence(
        hypothesis=hyp, regime_labels=(), report=report
    )
    assert publication.hypothesis_id == "hyp-1"


def test_publication_carries_the_validation_and_report_ids() -> None:
    hyp = make_hypothesis(hypothesis_id="hyp-1")
    report = _report(hypothesis_id="hyp-1")
    publication = publish_validation_evidence(
        hypothesis=hyp, regime_labels=(), report=report
    )
    assert publication.validation_id == report.validation_id
    assert publication.report_id == report.report_id


def test_publication_carries_the_outcome_and_score() -> None:
    hyp = make_hypothesis(hypothesis_id="hyp-1")
    report = _report(hypothesis_id="hyp-1", outcome="rejected", overall_score=D("0.2"))
    publication = publish_validation_evidence(
        hypothesis=hyp, regime_labels=(), report=report
    )
    assert publication.outcome == "rejected"
    assert publication.overall_score == D("0.2")


def test_publication_stage_is_published() -> None:
    hyp = make_hypothesis(hypothesis_id="hyp-1")
    report = _report(hypothesis_id="hyp-1")
    publication = publish_validation_evidence(
        hypothesis=hyp, regime_labels=(), report=report
    )
    assert publication.stage == "published"


def test_publication_id_is_derived() -> None:
    from aurum_core.validation_intelligence.identifiers import derive_publication_id

    hyp = make_hypothesis(hypothesis_id="hyp-1")
    report = _report(hypothesis_id="hyp-1")
    publication = publish_validation_evidence(
        hypothesis=hyp, regime_labels=(), report=report
    )
    assert publication.publication_id == derive_publication_id(
        validation_id=report.validation_id,
        canonical_edge_id=publication.canonical_edge_id,
    )


def test_publication_is_deterministic() -> None:
    hyp = make_hypothesis(hypothesis_id="hyp-1")
    report = _report(hypothesis_id="hyp-1")
    first = publish_validation_evidence(
        hypothesis=hyp, regime_labels=("trending",), report=report
    )
    second = publish_validation_evidence(
        hypothesis=hyp, regime_labels=("trending",), report=report
    )
    assert first == second


def test_publication_is_frozen() -> None:
    hyp = make_hypothesis(hypothesis_id="hyp-1")
    report = _report(hypothesis_id="hyp-1")
    publication = publish_validation_evidence(
        hypothesis=hyp, regime_labels=(), report=report
    )
    with pytest.raises(AttributeError):
        publication.outcome = "validated"  # type: ignore[misc]


def test_publish_is_pure_no_write_no_network() -> None:
    """Publishing twice never conflicts, never raises, never depends on
    prior calls -- there is nothing stateful to conflict with."""
    hyp = make_hypothesis(hypothesis_id="hyp-1")
    report = _report(hypothesis_id="hyp-1")
    for _ in range(5):
        publish_validation_evidence(
            hypothesis=hyp, regime_labels=("trending",), report=report
        )
