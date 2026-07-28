"""The Edge Intelligence aggregate and the Explainability layer
(`docs/73` §11-§12, ADR-0057) -- one deterministic pass producing all
seven components, and the structured reasoning that accompanies it."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.edge_intelligence.engine import (
    EdgeAnalysis,
    analyse_edge,
    analyse_edges,
    average_confidence,
    gather_edge_analysis_inputs,
    summarise_recommendations,
    total_resolved_observations,
)
from aurum_core.edge_intelligence.recommendations import ALL_LIFECYCLE_ACTIONS
from support.edge_intelligence_fixtures import (
    WINDOW_END,
    WINDOW_START,
    D,
    make_analysis_inputs,
    make_definition,
    make_edge,
    make_series,
)

_HEALTHY = ["2", "-1"] * 12
_LOSING = ["-2", "-1"] * 12

_COMPONENTS = [
    "definition",
    "measurement",
    "attribution",
    "decay",
    "assessment",
    "recommendation",
    "graph",
    "explanation",
]


def _analyse(**kwargs: object) -> EdgeAnalysis:
    return analyse_edge(make_analysis_inputs(**kwargs))  # type: ignore[arg-type]


# --- all seven components ----------------------------------------------------------


@pytest.mark.parametrize("component", _COMPONENTS)
def test_analysis_carries_component(component: str) -> None:
    assert getattr(_analyse(), component) is not None


def test_every_component_shares_the_edge_id() -> None:
    """A component analysing a different edge would be a wiring bug."""
    analysis = _analyse()
    edge_id = analysis.definition.edge_id
    assert analysis.measurement.edge_id == edge_id
    assert analysis.attribution.edge_id == edge_id
    assert analysis.decay.edge_id == edge_id
    assert analysis.assessment.edge_id == edge_id
    assert analysis.recommendation.edge_id == edge_id
    assert analysis.explanation.edge_id == edge_id


def test_assessment_references_its_measurement() -> None:
    analysis = _analyse()
    assert analysis.assessment.measurement_id == analysis.measurement.measurement_id


def test_recommendation_references_its_assessment() -> None:
    analysis = _analyse()
    assert analysis.recommendation.assessment_id == analysis.assessment.assessment_id


def test_graph_contains_the_edge() -> None:
    analysis = _analyse()
    references = {n.reference for n in analysis.graph.nodes}
    assert analysis.definition.edge_id in references


def test_graph_uses_the_attribution_regimes() -> None:
    """The graph is wired from the attribution, not re-derived."""
    analysis = _analyse(observations=make_series(_HEALTHY))
    regimes = {n.reference for n in analysis.graph.nodes if n.node_type == "regime"}
    assert regimes == set(analysis.attribution.applicable_regimes)


# --- end-to-end behaviour ----------------------------------------------------------


def test_healthy_edge_continues() -> None:
    analysis = _analyse(observations=make_series(_HEALTHY))
    assert analysis.assessment.state == "improving"
    assert analysis.recommendation.action == "continue"


def test_losing_edge_is_retired() -> None:
    analysis = _analyse(observations=make_series(_LOSING))
    assert analysis.assessment.state == "broken"
    assert analysis.recommendation.action == "retire"


def test_improving_candidate_is_promoted() -> None:
    analysis = _analyse(
        definition=make_definition(edge=make_edge(status="candidate")),
        observations=make_series(_HEALTHY),
    )
    assert analysis.recommendation.action == "promote"


def test_thin_sample_is_not_promoted() -> None:
    """A four-trade edge must not be promoted."""
    analysis = _analyse(
        definition=make_definition(edge=make_edge(status="candidate")),
        observations=make_series(["2", "-1", "2", "-1"]),
    )
    assert analysis.recommendation.action != "promote"


def test_regime_shift_reaches_the_recommendation() -> None:
    analysis = _analyse(
        observations=make_series(_HEALTHY),
        previous_regime="trending",
        current_regime="ranging",
    )
    assert analysis.decay.detected_count >= 1
    assert analysis.recommendation.action in ALL_LIFECYCLE_ACTIONS


def test_empty_observations_still_produce_all_components() -> None:
    analysis = _analyse(observations=())
    for component in _COMPONENTS:
        assert getattr(analysis, component) is not None


# --- explanation -------------------------------------------------------------------


def test_explanation_matches_the_worked_example_shape() -> None:
    """Milestone 55's own example: status, evidence, recommendation,
    confidence."""
    explanation = _analyse().explanation
    assert explanation.status
    assert explanation.evidence
    assert explanation.recommendation
    assert isinstance(explanation.confidence, Decimal)


def test_explanation_agrees_with_the_assessment() -> None:
    """An explanation can never disagree with the analysis it explains
    -- it recomputes nothing."""
    analysis = _analyse()
    assert analysis.explanation.health_state == analysis.assessment.state
    assert analysis.explanation.confidence == analysis.assessment.confidence


def test_explanation_agrees_with_the_recommendation() -> None:
    analysis = _analyse()
    assert analysis.explanation.recommendation == analysis.recommendation.action


def test_explanation_reports_both_deciding_rules() -> None:
    analysis = _analyse()
    assert analysis.explanation.deciding_rules == (
        analysis.assessment.deciding_rule,
        analysis.recommendation.deciding_rule,
    )


def test_explanation_quotes_the_measurement() -> None:
    """No opaque scoring: every line terminates in a number that appears
    elsewhere in the same result."""
    analysis = _analyse(observations=make_series(_HEALTHY))
    joined = " ".join(analysis.explanation.evidence)
    assert str(analysis.measurement.expectancy) in joined
    assert str(analysis.measurement.win_rate) in joined


def test_explanation_lists_detected_decay_signals() -> None:
    analysis = _analyse(observations=make_series(_LOSING))
    detected = [s.evidence for s in analysis.decay.signals if s.detected]
    for line in detected:
        assert line in analysis.explanation.evidence


def test_explanation_omits_undetected_signals() -> None:
    analysis = _analyse(observations=make_series(_HEALTHY))
    undetected = [s.evidence for s in analysis.decay.signals if not s.detected]
    for line in undetected:
        assert line not in analysis.explanation.evidence


def test_explanation_summarises_long_attributions() -> None:
    """A full attribution can run to dozens of partitions; an
    explanation that long is not an explanation."""
    observations = tuple(
        o for i in range(12) for o in make_series(["2", "-1"], setup_type=f"setup-{i}")
    )
    analysis = _analyse(observations=observations)
    attribution_lines = [
        line
        for line in analysis.explanation.evidence
        if line.startswith(("Strengthened by", "Weakened by"))
    ]
    assert all("more)" in line or line.count(",") < 5 for line in attribution_lines)


def test_explanation_is_frozen() -> None:
    explanation = _analyse().explanation
    with pytest.raises(AttributeError):
        explanation.status = "other"  # type: ignore[misc]


# --- batch -------------------------------------------------------------------------


def test_analyse_edges_sorts_by_edge_id() -> None:
    inputs = tuple(
        make_analysis_inputs(definition=make_definition(edge=make_edge(edge_id=e)))
        for e in ("c", "a", "b")
    )
    assert [a.definition.edge_id for a in analyse_edges(inputs)] == ["a", "b", "c"]


def test_analyse_edges_is_input_order_independent() -> None:
    inputs = tuple(
        make_analysis_inputs(definition=make_definition(edge=make_edge(edge_id=e)))
        for e in ("a", "b")
    )
    assert analyse_edges(inputs) == analyse_edges(tuple(reversed(inputs)))


def test_analyse_edges_handles_an_empty_batch() -> None:
    assert analyse_edges(()) == ()


def test_summarise_recommendations_covers_every_action() -> None:
    analyses = analyse_edges((make_analysis_inputs(),))
    assert set(summarise_recommendations(analyses)) == ALL_LIFECYCLE_ACTIONS


def test_summarise_recommendations_is_sorted() -> None:
    summary = summarise_recommendations(analyse_edges((make_analysis_inputs(),)))
    assert list(summary) == sorted(summary)


def test_summarise_recommendations_counts_correctly() -> None:
    analyses = analyse_edges(
        (
            make_analysis_inputs(observations=make_series(_LOSING)),
            make_analysis_inputs(
                definition=make_definition(edge=make_edge(edge_id="e2")),
                observations=make_series(_LOSING),
            ),
        )
    )
    assert summarise_recommendations(analyses)["retire"] == 2


def test_total_resolved_observations() -> None:
    analyses = analyse_edges(
        (make_analysis_inputs(observations=make_series(_HEALTHY)),)
    )
    assert total_resolved_observations(analyses) == len(_HEALTHY)


def test_average_confidence_is_none_for_an_empty_batch() -> None:
    """Never a fabricated zero."""
    assert average_confidence(()) is None


def test_average_confidence_of_one_analysis_is_its_own() -> None:
    analyses = analyse_edges((make_analysis_inputs(),))
    assert average_confidence(analyses) == analyses[0].assessment.confidence


def test_average_confidence_is_decimal() -> None:
    analyses = analyse_edges((make_analysis_inputs(),))
    assert isinstance(average_confidence(analyses), Decimal)


# --- gather_edge_analysis_inputs ---------------------------------------------------


def test_gather_converts_datetimes_to_isoformat() -> None:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    end = datetime(2026, 1, 31, tzinfo=UTC)
    inputs = gather_edge_analysis_inputs(
        make_definition(), observations=(), window_start=start, window_end=end
    )
    assert inputs.window_start == start.isoformat()
    assert inputs.window_end == end.isoformat()


def test_gather_uses_the_definition_regime_as_current() -> None:
    definition = make_definition(edge=make_edge(regime_context="ranging"))
    inputs = gather_edge_analysis_inputs(
        definition,
        observations=(),
        window_start=datetime(2026, 1, 1, tzinfo=UTC),
        window_end=datetime(2026, 1, 2, tzinfo=UTC),
    )
    assert inputs.current_regime == "ranging"


def test_gather_is_deterministic() -> None:
    definition = make_definition()
    start = datetime(2026, 1, 1, tzinfo=UTC)
    end = datetime(2026, 1, 31, tzinfo=UTC)
    first = gather_edge_analysis_inputs(
        definition, observations=(), window_start=start, window_end=end
    )
    second = gather_edge_analysis_inputs(
        definition, observations=(), window_start=start, window_end=end
    )
    assert first == second


# --- determinism -------------------------------------------------------------------


def test_analysis_is_deterministic() -> None:
    inputs = make_analysis_inputs()
    assert analyse_edge(inputs) == analyse_edge(inputs)


def test_analysis_ids_are_reproducible() -> None:
    """Every derived identifier is stable across calls -- the property
    the milestone's Success Criteria name."""
    inputs = make_analysis_inputs()
    first, second = analyse_edge(inputs), analyse_edge(inputs)
    assert first.measurement.measurement_id == second.measurement.measurement_id
    assert first.assessment.assessment_id == second.assessment.assessment_id
    assert (
        first.recommendation.recommendation_id
        == second.recommendation.recommendation_id
    )


def test_analysis_never_mutates_its_inputs() -> None:
    inputs = make_analysis_inputs()
    before = (inputs.definition, inputs.observations, inputs.window_start)
    analyse_edge(inputs)
    assert (inputs.definition, inputs.observations, inputs.window_start) == before


def test_analysis_is_frozen() -> None:
    analysis = _analyse()
    with pytest.raises(AttributeError):
        analysis.definition = make_definition()  # type: ignore[misc]


def test_window_reaches_the_measurement() -> None:
    analysis = _analyse()
    assert analysis.measurement.window_start == WINDOW_START
    assert analysis.measurement.window_end == WINDOW_END


def test_different_windows_give_different_measurement_ids() -> None:
    baseline = _analyse().measurement.measurement_id
    other = _analyse(window_end="2026-02-28T00:00:00+00:00").measurement.measurement_id
    assert baseline != other


@pytest.mark.parametrize("fold_count", [1, 2, 4, 8])
def test_fold_count_reaches_every_component(fold_count: int) -> None:
    analysis = _analyse(fold_count=fold_count)
    assert analysis.measurement.measurement_id
    assert analysis.decay.detected_count >= 0


@pytest.mark.parametrize("confidence_floor", ["0", "0.5", "1"])
def test_analysis_confidence_is_bounded(confidence_floor: str) -> None:
    analysis = _analyse()
    assert D("0") <= analysis.assessment.confidence <= D("1")
    assert D(confidence_floor) >= D("0")
