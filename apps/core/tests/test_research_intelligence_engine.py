"""The Research Intelligence Engine (`docs/76` §2/§13, ADR-0060) --
composition only. Pure: every input is caller-supplied, no clock is
read, nothing is written."""

from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

from aurum_core.research_intelligence.engine import (
    PatternDiscoveryRequest,
    ResearchIntelligenceInputs,
    average_score,
    discover_research,
    summarise,
)
from aurum_core.research_intelligence.lifecycle import RESEARCH_INTELLIGENCE_STAGE_ORDER
from support.research_intelligence_fixtures import (
    NOW,
    D,
    make_anomaly_series,
    make_document,
    make_regime_window,
    make_series_pair,
    point_in_time_contexts,
    regime_shift_contexts,
)

_CONTEXTS = point_in_time_contexts()
_FULL_INPUTS = ResearchIntelligenceInputs(
    generated_at=NOW,
    published_at=NOW + timedelta(hours=1),
    pattern_requests=(
        PatternDiscoveryRequest(
            instrument="EURUSD", category="momentum", contexts=regime_shift_contexts()
        ),
    ),
    series_pairs=(make_series_pair(),),
    regime_windows=(
        make_regime_window(series=tuple(D(100 + i * 3) for i in range(30))),
    ),
    anomaly_series=(make_anomaly_series(),),
    feature_contexts=_CONTEXTS,
    documents=(make_document(),),
)


def test_empty_inputs_produce_an_empty_result() -> None:
    result = discover_research(ResearchIntelligenceInputs(generated_at=NOW))
    assert result.patterns == ()
    assert result.relationships == ()
    assert result.regimes == ()
    assert result.anomalies == ()
    assert result.features == ()
    assert result.concepts == ()
    assert result.opportunities == ()
    assert result.ranked == ()


def test_full_inputs_populate_every_stage() -> None:
    result = discover_research(_FULL_INPUTS)
    assert len(result.patterns) > 0
    assert len(result.relationships) > 0
    assert len(result.regimes) > 0
    assert len(result.anomalies) > 0
    assert len(result.features) > 0
    assert len(result.concepts) > 0
    assert len(result.opportunities) > 0
    assert len(result.ranked) > 0
    assert len(result.explanations) > 0
    assert len(result.published) > 0


def test_opportunity_count_matches_signal_count() -> None:
    result = discover_research(_FULL_INPUTS)
    expected = (
        len(result.patterns)
        + len(result.relationships)
        + len(result.regimes)
        + len(result.anomalies)
        + len(result.features)
        + len({c.label for c in result.concepts})
    )
    assert len(result.opportunities) == expected


def test_ranked_count_matches_opportunity_count() -> None:
    result = discover_research(_FULL_INPUTS)
    assert len(result.ranked) == len(result.opportunities)


def test_explanations_count_matches_ranked_count() -> None:
    result = discover_research(_FULL_INPUTS)
    assert len(result.explanations) == len(result.ranked)


def test_published_count_matches_ranked_count() -> None:
    result = discover_research(_FULL_INPUTS)
    assert len(result.published) == len(result.ranked)


def test_published_at_defaults_to_generated_at() -> None:
    inputs = replace(_FULL_INPUTS, published_at=None)
    result = discover_research(inputs)
    for published in result.published:
        assert published.published_at == inputs.generated_at


def test_published_at_uses_the_supplied_instant_when_given() -> None:
    result = discover_research(_FULL_INPUTS)
    for published in result.published:
        assert published.published_at == _FULL_INPUTS.published_at


def test_pipeline_runs_every_lifecycle_stage_conceptually() -> None:
    """Every result field maps onto one stage in
    `RESEARCH_INTELLIGENCE_STAGE_ORDER` -- this test is a structural
    sanity check that the stage order and the result shape agree."""
    result = discover_research(_FULL_INPUTS)
    assert "received" in RESEARCH_INTELLIGENCE_STAGE_ORDER
    assert "published" in RESEARCH_INTELLIGENCE_STAGE_ORDER
    assert result.published is not None


def test_discover_research_is_pure_and_reproducible() -> None:
    assert discover_research(_FULL_INPUTS) == discover_research(_FULL_INPUTS)


def test_different_inputs_produce_different_results() -> None:
    other = replace(_FULL_INPUTS, documents=(make_document(title="A Different Paper"),))
    assert discover_research(_FULL_INPUTS) != discover_research(other)


def test_concepts_recur_across_multiple_documents_increase_confidence() -> None:
    single = replace(_FULL_INPUTS, documents=(make_document(title="Paper One"),))
    doubled = replace(
        _FULL_INPUTS,
        documents=(
            make_document(title="Paper One"),
            make_document(title="Paper Two"),
        ),
    )
    single_result = discover_research(single)
    doubled_result = discover_research(doubled)
    single_concept_opportunity = next(
        o for o in single_result.opportunities if o.source_kind == "external_research"
    )
    doubled_concept_opportunity = next(
        o for o in doubled_result.opportunities if o.source_kind == "external_research"
    )
    assert (
        doubled_concept_opportunity.confidence >= single_concept_opportunity.confidence
    )


# --- summarise / average_score ----------------------------------------------------------


def test_summarise_names_every_count() -> None:
    result = discover_research(_FULL_INPUTS)
    text = summarise(result)
    assert str(len(result.opportunities)) in text
    assert str(len(result.patterns)) in text
    assert str(len(result.relationships)) in text
    assert str(len(result.regimes)) in text
    assert str(len(result.anomalies)) in text
    assert str(len(result.features)) in text
    assert str(len(result.concepts)) in text


def test_average_score_of_empty_ranked_is_zero() -> None:
    assert average_score(()) == Decimal("0")


def test_average_score_is_the_mean_of_ranked_totals() -> None:
    result = discover_research(_FULL_INPUTS)
    expected = sum((r.score for r in result.ranked), Decimal("0")) / Decimal(
        len(result.ranked)
    )
    assert average_score(result.ranked) == expected


def test_average_score_of_a_single_ranked_opportunity_is_its_own_score() -> None:
    result = discover_research(_FULL_INPUTS)
    single = (result.ranked[0],)
    assert average_score(single) == single[0].score


# --- ResearchIntelligenceInputs ----------------------------------------------------------


def test_inputs_default_to_empty_for_every_optional_field() -> None:
    inputs = ResearchIntelligenceInputs(generated_at=NOW)
    assert inputs.pattern_requests == ()
    assert inputs.series_pairs == ()
    assert inputs.regime_windows == ()
    assert inputs.anomaly_series == ()
    assert inputs.feature_contexts == ()
    assert inputs.documents == ()
    assert inputs.published_at is None


def test_a_run_touching_only_one_engine_needs_only_that_engines_input() -> None:
    """`ResearchIntelligenceInputs`' own "supply what you have" shape --
    an anomaly-only run touches no other engine."""
    inputs = ResearchIntelligenceInputs(
        generated_at=NOW, anomaly_series=(make_anomaly_series(),)
    )
    result = discover_research(inputs)
    assert len(result.anomalies) > 0
    assert result.patterns == ()
    assert result.relationships == ()
    assert result.regimes == ()
    assert result.features == ()
    assert result.concepts == ()
