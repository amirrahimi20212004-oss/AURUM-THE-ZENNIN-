"""The generic scoring primitive and hypothesis ranking (`docs/74`
§8, ADR-0058).

`scoring.py` is deliberately hypothesis-agnostic so future
prioritisation capabilities in this package reuse it rather than copying
it; these tests exercise it on its own terms, then separately as applied
by `ranking.py`."""

from decimal import Decimal

import pytest

from aurum_core.hypothesis_generation.ranking import (
    RankedHypothesis,
    rank_hypotheses,
    score_hypothesis,
    top_hypotheses,
)
from aurum_core.hypothesis_generation.scoring import (
    InvalidScoreComponentError,
    ScoreBreakdown,
    ScoreComponent,
    combine,
    explain_breakdown,
    make_component,
    ratio,
)
from support.hypothesis_generation_fixtures import (
    D,
    make_diverging_observations,
    make_hypotheses,
)

_RANKING_COMPONENTS = [
    "supporting_observations",
    "historical_consistency",
    "feature_stability",
    "regime_applicability",
    "confidence",
]


def _component(**kwargs: object) -> ScoreComponent:
    defaults: dict[str, object] = {
        "name": "c",
        "value": D("0.5"),
        "weight": D("1"),
        "explanation": "because",
    }
    defaults.update(kwargs)
    return make_component(**defaults)  # type: ignore[arg-type]


# --- make_component ----------------------------------------------------------------


def test_valid_component_is_built() -> None:
    assert _component().name == "c"


@pytest.mark.parametrize("value", ["-0.1", "1.1", "2", "-5"])
def test_value_outside_unit_interval_is_rejected(value: str) -> None:
    """A number that still appears while being meaningless is worse than
    a failure."""
    with pytest.raises(InvalidScoreComponentError):
        _component(value=D(value))


@pytest.mark.parametrize("value", ["0", "0.5", "1"])
def test_value_inside_unit_interval_is_accepted(value: str) -> None:
    assert _component(value=D(value))


def test_negative_weight_is_rejected() -> None:
    with pytest.raises(InvalidScoreComponentError):
        _component(weight=D("-1"))


def test_zero_weight_is_accepted() -> None:
    assert _component(weight=D("0"))


def test_missing_explanation_is_rejected() -> None:
    """ "Every score must be explainable" enforced structurally: a
    component cannot exist without an explanation."""
    with pytest.raises(InvalidScoreComponentError):
        _component(explanation="")


def test_invalid_component_error_is_a_value_error() -> None:
    assert issubclass(InvalidScoreComponentError, ValueError)


def test_component_is_frozen() -> None:
    component = _component()
    with pytest.raises(AttributeError):
        component.value = D("1")  # type: ignore[misc]


def test_components_sort_by_name() -> None:
    first = _component(name="a")
    second = _component(name="z")
    assert sorted((second, first)) == [first, second]


# --- combine -----------------------------------------------------------------------


def test_combine_computes_a_weighted_mean() -> None:
    breakdown = combine(
        (
            _component(name="a", value=D("1"), weight=D("1")),
            _component(name="b", value=D("0"), weight=D("1")),
        )
    )
    assert breakdown.total == D("0.5")


def test_combine_respects_weights() -> None:
    breakdown = combine(
        (
            _component(name="a", value=D("1"), weight=D("3")),
            _component(name="b", value=D("0"), weight=D("1")),
        )
    )
    assert breakdown.total == D("0.75")


def test_combine_retains_every_component() -> None:
    """A total is never reported without the evidence that produced
    it."""
    breakdown = combine((_component(name="a"), _component(name="b")))
    assert len(breakdown.components) == 2


def test_combine_sorts_components() -> None:
    breakdown = combine((_component(name="z"), _component(name="a")))
    assert [c.name for c in breakdown.components] == ["a", "z"]


def test_combine_is_order_independent() -> None:
    first = _component(name="a", value=D("1"))
    second = _component(name="b", value=D("0"))
    assert combine((first, second)) == combine((second, first))


def test_combine_of_empty_is_zero() -> None:
    """ "No evidence" ranks last rather than aborting the run."""
    assert combine(()).total == D("0")


def test_combine_of_zero_weight_is_zero() -> None:
    breakdown = combine((_component(weight=D("0")),))
    assert breakdown.total == D("0")


def test_combine_total_is_bounded() -> None:
    breakdown = combine(
        (_component(value=D("1"), weight=D("2")), _component(name="b", value=D("1")))
    )
    assert D("0") <= breakdown.total <= D("1")


def test_breakdown_component_lookup() -> None:
    breakdown = combine((_component(name="alpha"),))
    assert breakdown.component("alpha").name == "alpha"


def test_breakdown_component_lookup_raises_for_unknown() -> None:
    with pytest.raises(KeyError):
        combine((_component(name="alpha"),)).component("beta")


def test_breakdown_is_frozen() -> None:
    breakdown = combine((_component(),))
    with pytest.raises(AttributeError):
        breakdown.total = D("1")  # type: ignore[misc]


# --- explain_breakdown -------------------------------------------------------------


def test_explain_breakdown_has_a_line_per_component_plus_total() -> None:
    breakdown = combine((_component(name="a"), _component(name="b")))
    assert len(explain_breakdown(breakdown)) == 3


def test_explain_breakdown_quotes_every_explanation() -> None:
    breakdown = combine((_component(name="a", explanation="the reason"),))
    assert any("the reason" in line for line in explain_breakdown(breakdown))


def test_explain_breakdown_ends_with_the_total() -> None:
    breakdown = combine((_component(),))
    assert explain_breakdown(breakdown)[-1].startswith("total:")


def test_explain_breakdown_of_empty() -> None:
    assert len(explain_breakdown(combine(()))) == 1


# --- ratio -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("numerator", "denominator", "expected"),
    [(1, 2, "0.5"), (0, 5, "0"), (5, 5, "1"), (10, 5, "1"), (3, 4, "0.75")],
)
def test_ratio(numerator: int, denominator: int, expected: str) -> None:
    assert ratio(numerator, denominator) == D(expected)


@pytest.mark.parametrize("denominator", [0, -1, -10])
def test_ratio_of_non_positive_denominator_is_zero(denominator: int) -> None:
    assert ratio(5, denominator) == D("0")


def test_ratio_is_capped_at_one() -> None:
    assert ratio(100, 1) == D("1")


def test_ratio_is_decimal() -> None:
    assert isinstance(ratio(1, 2), Decimal)


# --- ranking -----------------------------------------------------------------------


@pytest.mark.parametrize("name", _RANKING_COMPONENTS)
def test_ranking_scores_every_named_dimension(name: str) -> None:
    """The five evidence dimensions the milestone names."""
    breakdown = score_hypothesis(make_hypotheses()[0])
    assert breakdown.component(name)


@pytest.mark.parametrize("name", _RANKING_COMPONENTS)
def test_every_ranking_component_is_explained(name: str) -> None:
    breakdown = score_hypothesis(make_hypotheses()[0])
    assert breakdown.component(name).explanation


def test_ranking_score_is_bounded() -> None:
    breakdown = score_hypothesis(make_hypotheses()[0])
    assert D("0") <= breakdown.total <= D("1")


def test_rank_hypotheses_assigns_contiguous_ranks() -> None:
    ranked = rank_hypotheses(make_hypotheses())
    assert [r.rank for r in ranked] == list(range(1, len(ranked) + 1))


def test_rank_hypotheses_orders_by_descending_score() -> None:
    ranked = rank_hypotheses(make_hypotheses())
    scores = [r.score for r in ranked]
    assert scores == sorted(scores, reverse=True)


def test_rank_hypotheses_never_filters() -> None:
    """A low-scoring hypothesis ranks last, never disappears."""
    hypotheses = make_hypotheses()
    assert len(rank_hypotheses(hypotheses)) == len(hypotheses)


def test_rank_hypotheses_handles_empty() -> None:
    assert rank_hypotheses(()) == ()


def test_rank_hypotheses_is_deterministic() -> None:
    hypotheses = make_hypotheses()
    assert rank_hypotheses(hypotheses) == rank_hypotheses(hypotheses)


def test_rank_hypotheses_is_input_order_independent() -> None:
    """Ties are broken by content address, so the ranking cannot inherit
    generation order."""
    hypotheses = make_hypotheses()
    forward = rank_hypotheses(hypotheses)
    backward = rank_hypotheses(tuple(reversed(hypotheses)))
    assert [r.hypothesis.hypothesis_id for r in forward] == [
        r.hypothesis.hypothesis_id for r in backward
    ]


def test_ranked_hypothesis_carries_its_breakdown() -> None:
    """A rank can never be reported without its justification."""
    ranked = rank_hypotheses(make_hypotheses())[0]
    assert ranked.breakdown.components


def test_ranked_score_matches_its_breakdown_total() -> None:
    ranked = rank_hypotheses(make_hypotheses())[0]
    assert ranked.score == ranked.breakdown.total


def test_consistency_component_reads_the_observations() -> None:
    observations = make_diverging_observations()
    hypothesis = make_hypotheses(observations)[0]
    with_observations = score_hypothesis(hypothesis, observations=observations)
    without = score_hypothesis(hypothesis)
    assert (
        with_observations.component("historical_consistency").value
        != without.component("historical_consistency").value
    )


def test_consistency_without_observations_scores_zero() -> None:
    hypothesis = make_hypotheses()[0]
    breakdown = score_hypothesis(hypothesis)
    assert breakdown.component("historical_consistency").value == D("0")


@pytest.mark.parametrize("limit", [0, 1, 2, 100])
def test_top_hypotheses_limits(limit: int) -> None:
    ranked = rank_hypotheses(make_hypotheses())
    assert len(top_hypotheses(ranked, limit=limit)) == min(limit, len(ranked))


def test_top_hypotheses_rejects_a_negative_limit() -> None:
    with pytest.raises(ValueError, match="negative"):
        top_hypotheses(rank_hypotheses(make_hypotheses()), limit=-1)


def test_top_hypotheses_preserves_rank_order() -> None:
    ranked = rank_hypotheses(make_hypotheses())
    assert top_hypotheses(ranked, limit=2) == ranked[:2]


def test_ranked_hypothesis_type_is_exported() -> None:
    assert RankedHypothesis is not None
    assert ScoreBreakdown is not None
