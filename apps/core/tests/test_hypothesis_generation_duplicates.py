"""Duplicate Detection (`docs/74` §9, ADR-0058).

The load-bearing property is that **nothing here removes a hypothesis**.
The milestone requires that hypotheses are never silently discarded, so
several tests below assert the input set survives every operation
unchanged."""

from dataclasses import replace

import pytest

from aurum_core.hypothesis_generation.duplicates import (
    ALL_DUPLICATE_RELATIONS,
    MIN_OVERLAP,
    RELATION_ORDER,
    DuplicateRelation,
    compare_hypotheses,
    contradictions,
    detect_duplicates,
    findings_of_relation,
    recommend_merges,
)
from aurum_core.hypothesis_generation.hypotheses import CandidateHypothesis
from support.hypothesis_generation_fixtures import D, make_hypotheses

_RELATIONS: list[DuplicateRelation] = ["identical", "overlapping", "contradictory"]


def _base() -> CandidateHypothesis:
    return make_hypotheses()[0]


def _variant(**kwargs: object) -> CandidateHypothesis:
    return replace(_base(), **kwargs)  # type: ignore[arg-type]


# --- vocabulary --------------------------------------------------------------------


def test_there_are_three_relations() -> None:
    """Exactly the three the milestone names."""
    assert {"identical", "overlapping", "contradictory"} == ALL_DUPLICATE_RELATIONS


def test_relation_order_covers_every_relation() -> None:
    assert set(RELATION_ORDER) == ALL_DUPLICATE_RELATIONS


def test_min_overlap_is_exported() -> None:
    """Named so a reviewer can disagree with it without reading the
    function."""
    assert D("0") < MIN_OVERLAP <= D("1")


# --- identical ---------------------------------------------------------------------


def test_identical_hypotheses_are_detected() -> None:
    """Detectable by content address before any similarity measure
    runs."""
    hypothesis = _base()
    finding = compare_hypotheses(hypothesis, hypothesis)
    assert finding is not None
    assert finding.relation == "identical"


def test_identical_detection_uses_the_content_address() -> None:
    hypothesis = _base()
    finding = compare_hypotheses(hypothesis, replace(hypothesis))
    assert finding is not None
    assert finding.relation == "identical"


# --- contradictory -----------------------------------------------------------------


def test_opposing_directions_over_shared_subject_matter_contradict() -> None:
    left = _variant(expected_direction="long", hypothesis_id="hyp-a")
    right = _variant(expected_direction="short", hypothesis_id="hyp-b")
    finding = compare_hypotheses(left, right)
    assert finding is not None
    assert finding.relation == "contradictory"


def test_opposing_directions_without_shared_subject_matter_do_not_contradict() -> None:
    """Two unrelated hypotheses pointing opposite ways are not in
    conflict."""
    left = _variant(
        expected_direction="long",
        hypothesis_id="hyp-a",
        affected_assets=("BTC/USD",),
        supporting_observations=("feature:a@t",),
    )
    right = _variant(
        expected_direction="short",
        hypothesis_id="hyp-b",
        affected_assets=("ETH/USD",),
        supporting_observations=("feature:b@t",),
    )
    finding = compare_hypotheses(left, right)
    assert finding is None or finding.relation != "contradictory"


@pytest.mark.parametrize(
    ("left_direction", "right_direction", "contradicts"),
    [
        ("long", "short", True),
        ("short", "long", True),
        ("long", "long", False),
        ("short", "short", False),
        ("long", "neutral", False),
        ("neutral", "short", False),
        ("undetermined", "long", False),
    ],
)
def test_direction_contradiction_matrix(
    left_direction: str, right_direction: str, contradicts: bool
) -> None:
    left = _variant(expected_direction=left_direction, hypothesis_id="hyp-a")
    right = _variant(expected_direction=right_direction, hypothesis_id="hyp-b")
    finding = compare_hypotheses(left, right)
    is_contradiction = finding is not None and finding.relation == "contradictory"
    assert is_contradiction is contradicts


def test_contradictions_accessor_filters() -> None:
    left = _variant(expected_direction="long", hypothesis_id="hyp-a")
    right = _variant(expected_direction="short", hypothesis_id="hyp-b")
    findings = detect_duplicates((left, right))
    assert len(contradictions(findings)) == 1


# --- overlapping -------------------------------------------------------------------


def test_overlapping_hypotheses_are_detected() -> None:
    left = _variant(hypothesis_id="hyp-a")
    right = _variant(hypothesis_id="hyp-b")
    finding = compare_hypotheses(left, right)
    assert finding is not None
    assert finding.relation == "overlapping"


def test_unrelated_hypotheses_produce_no_finding() -> None:
    """An absence of relation is not itself a finding."""
    left = _variant(
        hypothesis_id="hyp-a",
        affected_assets=("BTC/USD",),
        supporting_observations=("feature:a@t",),
    )
    right = _variant(
        hypothesis_id="hyp-b",
        affected_assets=("ETH/USD",),
        supporting_observations=("feature:z@t",),
    )
    assert compare_hypotheses(left, right) is None


def test_finding_reports_shared_assets() -> None:
    left = _variant(hypothesis_id="hyp-a", affected_assets=("BTC/USD", "ETH/USD"))
    right = _variant(hypothesis_id="hyp-b", affected_assets=("BTC/USD",))
    finding = compare_hypotheses(left, right)
    assert finding is not None
    assert finding.shared_assets == ("BTC/USD",)


def test_finding_reports_shared_observations() -> None:
    left = _variant(hypothesis_id="hyp-a", supporting_observations=("x", "y"))
    right = _variant(hypothesis_id="hyp-b", supporting_observations=("y", "z"))
    finding = compare_hypotheses(left, right)
    assert finding is not None
    assert finding.shared_observations == ("y",)


def test_finding_reports_similarity() -> None:
    left = _variant(hypothesis_id="hyp-a")
    right = _variant(hypothesis_id="hyp-b")
    finding = compare_hypotheses(left, right)
    assert finding is not None
    assert D("0") <= finding.similarity <= D("1")


def test_finding_carries_evidence() -> None:
    finding = compare_hypotheses(
        _variant(hypothesis_id="a"), _variant(hypothesis_id="b")
    )
    assert finding is not None
    assert finding.evidence


# --- pair ordering -----------------------------------------------------------------


def test_pair_is_stored_with_the_lower_id_first() -> None:
    """A relation is reported once, never twice with operands
    swapped."""
    left = _variant(hypothesis_id="hyp-z")
    right = _variant(hypothesis_id="hyp-a")
    finding = compare_hypotheses(left, right)
    assert finding is not None
    assert finding.left_hypothesis_id == "hyp-a"


def test_comparison_is_symmetric() -> None:
    left = _variant(hypothesis_id="hyp-a")
    right = _variant(hypothesis_id="hyp-b")
    assert compare_hypotheses(left, right) == compare_hypotheses(right, left)


# --- detect_duplicates -------------------------------------------------------------


def test_detect_duplicates_compares_every_pair_once() -> None:
    hypotheses = tuple(_variant(hypothesis_id=f"hyp-{index}") for index in range(4))
    findings = detect_duplicates(hypotheses)
    pairs = {(f.left_hypothesis_id, f.right_hypothesis_id) for f in findings}
    assert len(pairs) == len(findings)


def test_detect_duplicates_never_removes_a_hypothesis() -> None:
    """The input survives unchanged -- the function has no way to modify
    it."""
    hypotheses = make_hypotheses()
    before = tuple(hypotheses)
    detect_duplicates(hypotheses)
    assert tuple(hypotheses) == before


def test_detect_duplicates_is_sorted() -> None:
    hypotheses = tuple(_variant(hypothesis_id=f"hyp-{i}") for i in range(4))
    findings = detect_duplicates(hypotheses)
    assert list(findings) == sorted(findings)


def test_detect_duplicates_is_input_order_independent() -> None:
    hypotheses = tuple(_variant(hypothesis_id=f"hyp-{i}") for i in range(3))
    assert detect_duplicates(hypotheses) == detect_duplicates(
        tuple(reversed(hypotheses))
    )


def test_detect_duplicates_handles_empty() -> None:
    assert detect_duplicates(()) == ()


def test_detect_duplicates_handles_a_single_hypothesis() -> None:
    assert detect_duplicates((_base(),)) == ()


@pytest.mark.parametrize("relation", _RELATIONS)
def test_findings_of_relation_filters(relation: DuplicateRelation) -> None:
    hypotheses = (
        _variant(hypothesis_id="hyp-a", expected_direction="long"),
        _variant(hypothesis_id="hyp-b", expected_direction="short"),
    )
    findings = detect_duplicates(hypotheses)
    assert all(
        f.relation == relation
        for f in findings_of_relation(findings, relation=relation)
    )


# --- merge recommendations ---------------------------------------------------------


def test_contradictions_never_produce_a_merge_recommendation() -> None:
    """Merging a disagreement would destroy exactly the disagreement
    worth investigating."""
    left = _variant(hypothesis_id="hyp-a", expected_direction="long")
    right = _variant(hypothesis_id="hyp-b", expected_direction="short")
    findings = detect_duplicates((left, right))
    assert contradictions(findings)
    assert recommend_merges(findings, hypotheses=(left, right)) == ()


def test_overlapping_pairs_produce_a_recommendation() -> None:
    left = _variant(hypothesis_id="hyp-a")
    right = _variant(hypothesis_id="hyp-b")
    findings = detect_duplicates((left, right))
    assert recommend_merges(findings, hypotheses=(left, right))


def test_merge_keeps_the_better_supported_hypothesis() -> None:
    left = _variant(hypothesis_id="hyp-a", supporting_observations=("x",))
    right = _variant(hypothesis_id="hyp-b", supporting_observations=("x", "y", "z"))
    findings = detect_duplicates((left, right))
    recommendations = recommend_merges(findings, hypotheses=(left, right))
    assert recommendations[0].keep_hypothesis_id == "hyp-b"


def test_merge_tiebreak_is_deterministic() -> None:
    """Equal support falls back to the lower id rather than input
    order."""
    left = _variant(hypothesis_id="hyp-a", supporting_observations=("x",))
    right = _variant(hypothesis_id="hyp-b", supporting_observations=("x",))
    findings = detect_duplicates((left, right))
    recommendations = recommend_merges(findings, hypotheses=(left, right))
    assert recommendations[0].keep_hypothesis_id == "hyp-a"


def test_merge_recommendation_carries_a_rationale() -> None:
    left = _variant(hypothesis_id="hyp-a")
    right = _variant(hypothesis_id="hyp-b")
    findings = detect_duplicates((left, right))
    assert recommend_merges(findings, hypotheses=(left, right))[0].rationale


def test_merge_recommendations_are_sorted() -> None:
    hypotheses = tuple(_variant(hypothesis_id=f"hyp-{i}") for i in range(4))
    findings = detect_duplicates(hypotheses)
    recommendations = recommend_merges(findings, hypotheses=hypotheses)
    assert list(recommendations) == sorted(recommendations)


def test_merge_recommendations_never_mutate_the_hypotheses() -> None:
    hypotheses = make_hypotheses()
    before = tuple(hypotheses)
    recommend_merges(detect_duplicates(hypotheses), hypotheses=hypotheses)
    assert tuple(hypotheses) == before


def test_merge_recommendation_skips_unknown_hypotheses() -> None:
    """A finding whose hypotheses are absent is skipped rather than
    raising -- the caller may legitimately pass a subset."""
    left = _variant(hypothesis_id="hyp-a")
    right = _variant(hypothesis_id="hyp-b")
    findings = detect_duplicates((left, right))
    assert recommend_merges(findings, hypotheses=()) == ()


def test_merge_recommendations_handle_empty_findings() -> None:
    assert recommend_merges((), hypotheses=make_hypotheses()) == ()


def test_merge_is_a_recommendation_not_an_action() -> None:
    """`recommend_merges` returns proposals; the hypothesis set it was
    given is unchanged."""
    hypotheses = tuple(_variant(hypothesis_id=f"hyp-{i}") for i in range(3))
    findings = detect_duplicates(hypotheses)
    recommendations = recommend_merges(findings, hypotheses=hypotheses)
    assert recommendations
    assert len(hypotheses) == 3


def test_finding_is_frozen() -> None:
    finding = compare_hypotheses(
        _variant(hypothesis_id="a"), _variant(hypothesis_id="b")
    )
    assert finding is not None
    with pytest.raises(AttributeError):
        finding.relation = "identical"  # type: ignore[misc]
