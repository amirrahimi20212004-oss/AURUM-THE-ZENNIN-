"""The Research Queue and Explainability (`docs/74` §10-§11,
ADR-0058) -- the point at which the engine's output becomes actionable
by a person, and the five questions every hypothesis must answer."""

from dataclasses import replace
from decimal import Decimal

import pytest

from aurum_core.hypothesis_generation.duplicates import (
    detect_duplicates,
    recommend_merges,
)
from aurum_core.hypothesis_generation.explanation import (
    HypothesisExplanation,
    explain_hypothesis,
    explain_ranked_hypotheses,
)
from aurum_core.hypothesis_generation.identifiers import derive_queue_entry_id
from aurum_core.hypothesis_generation.queue import (
    ResearchQueue,
    UnknownDatasetDomainError,
    build_queue_entry,
    build_research_queue,
    required_datasets,
    validation_plan,
)
from aurum_core.hypothesis_generation.ranking import RankedHypothesis, rank_hypotheses
from support.hypothesis_generation_fixtures import (
    make_diverging_observations,
    make_hypotheses,
    make_repeated,
)

_ENTRY_FIELDS = [
    "priority",
    "estimated_value",
    "required_datasets",
    "required_features",
    "validation_plan",
]

_EXPLANATION_FIELDS = [
    "why_generated",
    "supporting_evidence",
    "data_sources",
    "assumptions",
    "invalidation_conditions",
]


def _ranked() -> tuple[RankedHypothesis, ...]:
    return rank_hypotheses(make_hypotheses())


def _queue() -> ResearchQueue:
    return build_research_queue(_ranked())


# --- required fields ---------------------------------------------------------------


@pytest.mark.parametrize("field", _ENTRY_FIELDS)
def test_queue_entry_carries_required_field(field: str) -> None:
    """Every field the milestone's Research Queue section names."""
    entry = build_queue_entry(_ranked()[0])
    assert hasattr(entry, field)


def test_queue_entry_id_is_derived() -> None:
    ranked = _ranked()[0]
    entry = build_queue_entry(ranked)
    assert entry.queue_entry_id == derive_queue_entry_id(
        hypothesis_id=ranked.hypothesis.hypothesis_id,
        plan_reference="v1",
    )


# --- priority is rank --------------------------------------------------------------


def test_priority_is_the_hypothesis_rank() -> None:
    """The queue never reorders -- it cannot disagree with the ranking
    that justified it."""
    ranked = _ranked()
    queue = build_research_queue(ranked)
    assert [e.priority for e in queue.entries] == [r.rank for r in ranked]


def test_highest_quality_appears_first() -> None:
    queue = _queue()
    values = [e.estimated_value for e in queue.entries]
    assert values == sorted(values, reverse=True)


def test_estimated_value_is_the_score() -> None:
    ranked = _ranked()[0]
    entry = build_queue_entry(ranked)
    assert entry.estimated_value == ranked.score


def test_queue_total_count_matches_entries() -> None:
    queue = _queue()
    assert queue.total_count == len(queue.entries)


def test_queue_handles_empty() -> None:
    queue = build_research_queue(())
    assert queue.entries == ()
    assert queue.total_count == 0


# --- required datasets -------------------------------------------------------------


def test_required_datasets_are_derived_from_domains() -> None:
    hypothesis = make_hypotheses()[0]
    assert required_datasets(hypothesis) == ("feature_store",)


def test_required_datasets_include_every_contributing_domain() -> None:
    """A queue entry missing a dataset would send someone to do work
    they cannot start."""
    observations = make_diverging_observations() + make_repeated(
        count=2, domain="macro_event", subject="CPI", direction="stable"
    )
    hypotheses = make_hypotheses(observations)
    macro = [h for h in hypotheses if "CPI" in h.title]
    assert macro
    assert "macro_calendar" in required_datasets(macro[0])


def test_required_datasets_are_sorted_and_unique() -> None:
    observations = make_diverging_observations() + make_repeated(
        count=2, domain="macro_event", subject="CPI", direction="stable"
    )
    for hypothesis in make_hypotheses(observations):
        datasets = required_datasets(hypothesis)
        assert list(datasets) == sorted(set(datasets))


def test_unknown_domain_raises_rather_than_omitting() -> None:
    hypothesis = replace(
        make_hypotheses()[0], supporting_observations=("astrology:mercury@t",)
    )
    with pytest.raises(UnknownDatasetDomainError):
        required_datasets(hypothesis)


def test_unknown_dataset_error_is_a_value_error() -> None:
    assert issubclass(UnknownDatasetDomainError, ValueError)


def test_required_datasets_of_no_observations_is_empty() -> None:
    hypothesis = replace(make_hypotheses()[0], supporting_observations=())
    assert required_datasets(hypothesis) == ()


# --- validation plan ---------------------------------------------------------------


def test_validation_plan_is_ordered_and_non_empty() -> None:
    plan = validation_plan(make_hypotheses()[0])
    assert len(plan) >= 5


def test_validation_plan_tests_the_stated_assumptions() -> None:
    """The plan tests what the hypothesis actually claims rather than a
    generic checklist."""
    hypothesis = make_hypotheses()[0]
    plan = " ".join(validation_plan(hypothesis))
    assert hypothesis.assumptions[0] in plan


def test_validation_plan_checks_invalidation_conditions() -> None:
    hypothesis = make_hypotheses()[0]
    plan = " ".join(validation_plan(hypothesis))
    assert hypothesis.invalidation_conditions[0] in plan


def test_validation_plan_names_the_expected_direction() -> None:
    hypothesis = make_hypotheses()[0]
    plan = " ".join(validation_plan(hypothesis))
    assert hypothesis.expected_direction in plan


def test_validation_plan_requires_recording_negative_results() -> None:
    plan = " ".join(validation_plan(make_hypotheses()[0]))
    assert "negative" in plan.lower()


def test_validation_plan_requires_independent_reproduction() -> None:
    plan = " ".join(validation_plan(make_hypotheses()[0]))
    assert "independently" in plan


# --- merge recommendations travel with the queue -----------------------------------


def _overlapping_pair() -> tuple[object, ...]:
    """Two hypotheses that genuinely overlap.

    Constructed explicitly rather than taken from the pipeline: five
    hypotheses generated from five *distinct* relationships share only
    their asset, giving a Jaccard similarity around 0.11 -- well below
    the 0.5 threshold. That is correct behaviour (they are different
    ideas), so a merge test has to build the overlap it means to test.
    """
    base = make_hypotheses()[0]
    return (
        replace(base, hypothesis_id="hyp-a"),
        replace(base, hypothesis_id="hyp-b"),
    )


def test_pipeline_hypotheses_are_usually_not_duplicates() -> None:
    """Documents the real behaviour: distinct relationships produce
    distinct hypotheses, and the overlap threshold is strict enough that
    they are not reported as duplicates."""
    observations = make_diverging_observations() + make_repeated(
        count=2, subject="feature_c", direction="strengthening"
    )
    hypotheses = make_hypotheses(observations)
    assert len(hypotheses) > 1
    assert detect_duplicates(hypotheses) == ()


def test_queue_entry_carries_relevant_merge_recommendations() -> None:
    """A reviewer sees "these two may be the same" at the moment they
    decide what to work on."""
    hypotheses = _overlapping_pair()
    findings = detect_duplicates(hypotheses)  # type: ignore[arg-type]
    merges = recommend_merges(findings, hypotheses=hypotheses)  # type: ignore[arg-type]
    ranked = rank_hypotheses(hypotheses)  # type: ignore[arg-type]
    queue = build_research_queue(ranked, merge_recommendations=merges)
    assert any(e.merge_recommendations for e in queue.entries)


def test_queue_entry_omits_unrelated_merge_recommendations() -> None:
    ranked = rank_hypotheses(make_hypotheses())
    queue = build_research_queue(ranked, merge_recommendations=())
    assert all(e.merge_recommendations == () for e in queue.entries)


def test_queue_records_contradiction_count() -> None:
    queue = build_research_queue(_ranked(), contradiction_count=3)
    assert queue.contradiction_count == 3


def test_queue_is_deterministic() -> None:
    ranked = _ranked()
    assert build_research_queue(ranked) == build_research_queue(ranked)


# --- explainability: the five questions --------------------------------------------


@pytest.mark.parametrize("field", _EXPLANATION_FIELDS)
def test_explanation_answers_question(field: str) -> None:
    """The five questions the milestone requires every hypothesis to
    answer."""
    explanation = explain_hypothesis(make_hypotheses()[0])
    assert getattr(explanation, field)


def test_explanation_copies_the_generation_reason() -> None:
    """Nothing is recomputed -- an explanation can never disagree with
    the analysis it explains."""
    hypothesis = make_hypotheses()[0]
    explanation = explain_hypothesis(hypothesis)
    assert explanation.why_generated == hypothesis.generation_reason


def test_explanation_copies_the_supporting_observations() -> None:
    hypothesis = make_hypotheses()[0]
    assert (
        explain_hypothesis(hypothesis).supporting_evidence
        == hypothesis.supporting_observations
    )


def test_explanation_without_a_rank() -> None:
    """An unranked hypothesis still has to say why it exists."""
    explanation = explain_hypothesis(make_hypotheses()[0])
    assert explanation.rank is None
    assert explanation.score is None
    assert explanation.score_explanation == ()


def test_explanation_with_a_rank_includes_the_breakdown() -> None:
    ranked = rank_hypotheses(make_hypotheses())[0]
    explanation = explain_hypothesis(ranked.hypothesis, ranked=ranked)
    assert explanation.rank == 1
    assert explanation.score == ranked.score
    assert explanation.score_explanation


def test_explanation_score_lines_are_never_opaque() -> None:
    """Every line terminates in a number or a named component."""
    ranked = rank_hypotheses(make_hypotheses())[0]
    explanation = explain_hypothesis(ranked.hypothesis, ranked=ranked)
    assert all(":" in line for line in explanation.score_explanation)


def test_explanation_links_related_hypotheses() -> None:
    hypotheses = _overlapping_pair()
    findings = detect_duplicates(hypotheses)  # type: ignore[arg-type]
    explanation = explain_hypothesis(hypotheses[0], findings=findings)  # type: ignore[arg-type]
    assert explanation.related_hypotheses == ("hyp-b",)


def test_explanation_excludes_itself_from_related() -> None:
    hypotheses = _overlapping_pair()
    findings = detect_duplicates(hypotheses)  # type: ignore[arg-type]
    explanation = explain_hypothesis(hypotheses[0], findings=findings)  # type: ignore[arg-type]
    assert "hyp-a" not in explanation.related_hypotheses


def test_explanation_related_hypotheses_are_sorted() -> None:
    hypotheses = _overlapping_pair()
    findings = detect_duplicates(hypotheses)  # type: ignore[arg-type]
    explanation = explain_hypothesis(hypotheses[0], findings=findings)  # type: ignore[arg-type]
    assert list(explanation.related_hypotheses) == sorted(
        explanation.related_hypotheses
    )


def test_explanation_has_no_related_hypotheses_without_findings() -> None:
    explanation = explain_hypothesis(make_hypotheses()[0], findings=())
    assert explanation.related_hypotheses == ()


def test_explain_ranked_hypotheses_follows_rank_order() -> None:
    ranked = rank_hypotheses(make_hypotheses())
    explanations = explain_ranked_hypotheses(ranked)
    assert [e.rank for e in explanations] == [r.rank for r in ranked]


def test_explain_ranked_hypotheses_handles_empty() -> None:
    assert explain_ranked_hypotheses(()) == ()


def test_explanation_is_frozen() -> None:
    explanation = explain_hypothesis(make_hypotheses()[0])
    with pytest.raises(AttributeError):
        explanation.title = "other"  # type: ignore[misc]


def test_explanation_is_deterministic() -> None:
    hypothesis = make_hypotheses()[0]
    assert explain_hypothesis(hypothesis) == explain_hypothesis(hypothesis)


def test_explanation_score_is_decimal_when_ranked() -> None:
    ranked = rank_hypotheses(make_hypotheses())[0]
    explanation = explain_hypothesis(ranked.hypothesis, ranked=ranked)
    assert isinstance(explanation.score, Decimal)


def test_explanation_type_is_exported() -> None:
    assert HypothesisExplanation is not None
