"""Research Ranking (`docs/76` §5, ADR-0060) -- the seven named
evidence dimensions, built on `hypothesis_generation.scoring`. Never
filters; ties broken by `opportunity_id`."""

from aurum_core.research_intelligence.ranking import (
    rank_opportunities,
    score_opportunity,
    top_opportunities,
)
from support.research_intelligence_fixtures import D, make_opportunity


def test_score_opportunity_has_seven_components() -> None:
    opportunity = make_opportunity()
    breakdown = score_opportunity(opportunity, population=(opportunity,))
    assert len(breakdown.components) == 7


def test_score_opportunity_component_names_match_the_instruction() -> None:
    opportunity = make_opportunity()
    breakdown = score_opportunity(opportunity, population=(opportunity,))
    names = {c.name for c in breakdown.components}
    assert names == {
        "novelty",
        "evidence_strength",
        "feature_quality",
        "historical_frequency",
        "market_relevance",
        "diversity",
        "source_reliability",
    }


def test_score_opportunity_every_component_has_an_explanation() -> None:
    opportunity = make_opportunity()
    breakdown = score_opportunity(opportunity, population=(opportunity,))
    assert all(c.explanation for c in breakdown.components)


def test_score_opportunity_isolated_population_is_most_favourable() -> None:
    """Scoring an opportunity alone (`population=()`) is valid and gives
    the most favourable novelty/diversity value."""
    opportunity = make_opportunity()
    isolated = score_opportunity(opportunity, population=())
    crowded = score_opportunity(
        opportunity,
        population=(
            opportunity,
            make_opportunity(opportunity_id="rop-2", title=opportunity.title),
        ),
    )
    assert isolated.total >= crowded.total


def test_score_opportunity_evidence_strength_equals_confidence() -> None:
    opportunity = make_opportunity(confidence=D("0.42"))
    breakdown = score_opportunity(opportunity, population=(opportunity,))
    evidence_strength = next(
        c for c in breakdown.components if c.name == "evidence_strength"
    )
    assert evidence_strength.value == D("0.42")


def test_score_opportunity_higher_confidence_scores_higher() -> None:
    weak = make_opportunity(confidence=D("0.1"), opportunity_id="rop-weak")
    strong = make_opportunity(confidence=D("0.9"), opportunity_id="rop-strong")
    weak_score = score_opportunity(weak, population=(weak, strong))
    strong_score = score_opportunity(strong, population=(weak, strong))
    assert strong_score.total > weak_score.total


def test_score_opportunity_source_reliability_penalises_external_research() -> None:
    internal = make_opportunity(source_kind="pattern", opportunity_id="rop-internal")
    external = make_opportunity(
        source_kind="external_research", opportunity_id="rop-external"
    )
    internal_score = score_opportunity(internal, population=(internal, external))
    external_score = score_opportunity(external, population=(internal, external))
    internal_reliability = next(
        c for c in internal_score.components if c.name == "source_reliability"
    )
    external_reliability = next(
        c for c in external_score.components if c.name == "source_reliability"
    )
    assert internal_reliability.value > external_reliability.value


# --- rank_opportunities ---------------------------------------------------------------


def test_rank_opportunities_of_empty_is_empty() -> None:
    assert rank_opportunities(()) == ()


def test_rank_opportunities_never_filters() -> None:
    opportunities = (
        make_opportunity(confidence=D("0.01"), opportunity_id="rop-1"),
        make_opportunity(confidence=D("0.99"), opportunity_id="rop-2"),
    )
    ranked = rank_opportunities(opportunities)
    assert len(ranked) == len(opportunities)


def test_rank_opportunities_highest_score_first() -> None:
    opportunities = (
        make_opportunity(confidence=D("0.1"), opportunity_id="rop-weak"),
        make_opportunity(confidence=D("0.9"), opportunity_id="rop-strong"),
    )
    ranked = rank_opportunities(opportunities)
    assert ranked[0].opportunity.opportunity_id == "rop-strong"
    assert ranked[0].rank == 1


def test_rank_opportunities_is_contiguous_and_one_based() -> None:
    opportunities = tuple(
        make_opportunity(opportunity_id=f"rop-{i}", title=f"T{i}") for i in range(5)
    )
    ranked = rank_opportunities(opportunities)
    assert [r.rank for r in ranked] == [1, 2, 3, 4, 5]


def test_rank_opportunities_ties_broken_by_opportunity_id() -> None:
    tied = (
        make_opportunity(opportunity_id="rop-b", title="X"),
        make_opportunity(opportunity_id="rop-a", title="X"),
    )
    ranked = rank_opportunities(tied)
    assert ranked[0].opportunity.opportunity_id == "rop-a"


def test_rank_opportunities_is_deterministic() -> None:
    opportunities = (make_opportunity(),)
    assert rank_opportunities(opportunities) == rank_opportunities(opportunities)


def test_ranked_opportunity_score_property_matches_breakdown_total() -> None:
    ranked = rank_opportunities((make_opportunity(),))
    assert ranked[0].score == ranked[0].breakdown.total


def test_ranked_opportunity_priority_uses_the_same_bucketing_rule() -> None:
    from aurum_core.research_intelligence.opportunities import priority_from_score

    ranked = rank_opportunities((make_opportunity(),))
    assert ranked[0].priority == priority_from_score(ranked[0].score)


# --- top_opportunities ----------------------------------------------------------------


def test_top_opportunities_limits_the_result() -> None:
    opportunities = tuple(
        make_opportunity(opportunity_id=f"rop-{i}", title=f"T{i}") for i in range(5)
    )
    ranked = rank_opportunities(opportunities)
    assert len(top_opportunities(ranked, limit=2)) == 2


def test_top_opportunities_is_a_view_not_a_filter() -> None:
    """The top N by rank -- never a different order."""
    opportunities = tuple(
        make_opportunity(opportunity_id=f"rop-{i}", title=f"T{i}") for i in range(5)
    )
    ranked = rank_opportunities(opportunities)
    top = top_opportunities(ranked, limit=3)
    assert list(top) == list(ranked[:3])


def test_top_opportunities_rejects_negative_limit() -> None:
    import pytest

    ranked = rank_opportunities((make_opportunity(),))
    with pytest.raises(ValueError):
        top_opportunities(ranked, limit=-1)


def test_top_opportunities_limit_zero_is_empty() -> None:
    ranked = rank_opportunities((make_opportunity(),))
    assert top_opportunities(ranked, limit=0) == ()


def test_top_opportunities_limit_beyond_length_returns_everything() -> None:
    ranked = rank_opportunities((make_opportunity(),))
    assert len(top_opportunities(ranked, limit=100)) == 1
