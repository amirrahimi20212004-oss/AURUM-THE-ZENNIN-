"""The generation pipeline (`docs/74` §12, ADR-0058) -- one pure pass
from observations to a prioritised research queue."""

from decimal import Decimal

import pytest

from aurum_core.hypothesis_generation.engine import (
    GenerationResult,
    analyse,
    average_score,
    summarise,
)
from aurum_core.hypothesis_generation.observations import (
    InvalidObservationError,
    MarketObservation,
    UnknownObservationDomainError,
)
from support.hypothesis_generation_fixtures import (
    NOW,
    D,
    make_diverging_observations,
    make_observation,
    make_repeated,
)

_STAGES = [
    "observations",
    "patterns",
    "relationships",
    "hypotheses",
    "ranked",
    "findings",
    "merge_recommendations",
    "queue",
    "explanations",
]


def _rich() -> tuple[MarketObservation, ...]:
    return (
        *make_diverging_observations(),
        *make_repeated(count=2, subject="feature_c", direction="strengthening"),
        *make_repeated(
            count=2, domain="macro_event", subject="CPI", direction="stable"
        ),
        *make_repeated(
            count=2,
            domain="volatility",
            subject="iv_rank",
            direction="weakening",
            regime="contracting",
        ),
    )


# --- every stage is retained -------------------------------------------------------


@pytest.mark.parametrize("stage", _STAGES)
def test_result_retains_stage(stage: str) -> None:
    """Intermediate results are kept so the chain from observation to
    queue entry is inspectable end to end."""
    assert getattr(analyse(_rich()), stage) is not None


def test_result_is_frozen() -> None:
    result = analyse(_rich())
    with pytest.raises(AttributeError):
        result.patterns = ()  # type: ignore[misc]


def test_result_type_is_exported() -> None:
    assert GenerationResult is not None


# --- the pipeline runs end to end --------------------------------------------------


def test_pipeline_produces_hypotheses() -> None:
    assert analyse(_rich()).hypotheses


def test_pipeline_produces_a_queue() -> None:
    assert analyse(_rich()).queue.entries


def test_pipeline_produces_an_explanation_per_ranked_hypothesis() -> None:
    result = analyse(_rich())
    assert len(result.explanations) == len(result.ranked)


def test_queue_length_matches_ranked_length() -> None:
    result = analyse(_rich())
    assert result.queue.total_count == len(result.ranked)


def test_every_hypothesis_reaches_the_queue() -> None:
    """Nothing is silently discarded anywhere in the pipeline."""
    result = analyse(_rich())
    assert {h.hypothesis_id for h in result.hypotheses} == {
        e.hypothesis_id for e in result.queue.entries
    }


def test_every_hypothesis_is_explained() -> None:
    result = analyse(_rich())
    assert {h.hypothesis_id for h in result.hypotheses} == {
        e.hypothesis_id for e in result.explanations
    }


def test_observations_are_validated_and_sorted() -> None:
    result = analyse(_rich())
    assert list(result.observations) == sorted(result.observations)


# --- validation happens once, at the entry point -----------------------------------


def test_pipeline_rejects_an_unknown_domain() -> None:
    bad = MarketObservation(
        domain="astrology",  # type: ignore[arg-type]
        subject="mercury",
        observed_at=NOW,
    )
    with pytest.raises(UnknownObservationDomainError):
        analyse((bad,))


def test_pipeline_rejects_an_empty_subject() -> None:
    with pytest.raises(InvalidObservationError):
        analyse((make_observation(subject=""),))


def test_pipeline_rejects_an_out_of_range_confidence() -> None:
    with pytest.raises(InvalidObservationError):
        analyse((make_observation(confidence=D("5")),))


# --- degenerate inputs -------------------------------------------------------------


def test_pipeline_handles_no_observations() -> None:
    result = analyse(())
    assert result.hypotheses == ()
    assert result.queue.total_count == 0


def test_pipeline_handles_observations_with_no_patterns() -> None:
    """A single observation cannot form a pattern, so nothing
    downstream fires -- and that is not an error."""
    result = analyse(make_repeated(count=1, direction="strengthening"))
    assert result.patterns == ()
    assert result.hypotheses == ()


def test_pipeline_handles_directionless_observations() -> None:
    result = analyse(make_repeated(count=5, direction="unknown"))
    assert result.queue.total_count == 0


@pytest.mark.parametrize("count", [2, 3, 5, 10])
def test_pipeline_scales(count: int) -> None:
    result = analyse(make_diverging_observations(count=count))
    assert result.hypotheses


# --- determinism -------------------------------------------------------------------


def test_pipeline_is_deterministic() -> None:
    observations = _rich()
    assert analyse(observations) == analyse(observations)


def test_pipeline_is_input_order_independent() -> None:
    observations = _rich()
    forward = analyse(observations)
    backward = analyse(tuple(reversed(observations)))
    assert forward == backward


def test_pipeline_never_mutates_its_input() -> None:
    observations = _rich()
    before = tuple(observations)
    analyse(observations)
    assert tuple(observations) == before


def test_pipeline_identifiers_are_reproducible() -> None:
    observations = _rich()
    first, second = analyse(observations), analyse(observations)
    assert [h.hypothesis_id for h in first.hypotheses] == [
        h.hypothesis_id for h in second.hypotheses
    ]
    assert [e.queue_entry_id for e in first.queue.entries] == [
        e.queue_entry_id for e in second.queue.entries
    ]


@pytest.mark.parametrize("run", range(5))
def test_repeated_runs_are_stable(run: int) -> None:
    """Repeated, since a hash-seed-dependent ordering bug would only
    appear intermittently."""
    observations = _rich()
    assert analyse(observations) == analyse(observations)
    assert run >= 0


# --- summaries ---------------------------------------------------------------------


@pytest.mark.parametrize("key", [*_STAGES[:4], "queue_entries", "contradictions"])
def test_summarise_reports_key(key: str) -> None:
    assert key in summarise(analyse(_rich()))


def test_summarise_counts_match_the_result() -> None:
    result = analyse(_rich())
    summary = summarise(result)
    assert summary["observations"] == len(result.observations)
    assert summary["patterns"] == len(result.patterns)
    assert summary["hypotheses"] == len(result.hypotheses)
    assert summary["queue_entries"] == result.queue.total_count


def test_summarise_key_order_is_fixed() -> None:
    first = list(summarise(analyse(_rich())))
    second = list(summarise(analyse(_rich())))
    assert first == second


def test_summarise_of_empty_run() -> None:
    summary = summarise(analyse(()))
    assert all(value == 0 for value in summary.values())


def test_average_score_is_none_for_an_empty_run() -> None:
    """Never a fabricated zero."""
    assert average_score(analyse(())) is None


def test_average_score_is_decimal() -> None:
    assert isinstance(average_score(analyse(_rich())), Decimal)


def test_average_score_is_bounded() -> None:
    score = average_score(analyse(_rich()))
    assert score is not None
    assert D("0") <= score <= D("1")


def test_average_score_matches_the_ranked_mean() -> None:
    result = analyse(_rich())
    expected = sum((r.score for r in result.ranked), D("0")) / D(len(result.ranked))
    assert average_score(result) == expected


# --- the queue is a projection of the ranking --------------------------------------


def test_queue_order_matches_rank_order() -> None:
    result = analyse(_rich())
    assert [e.hypothesis_id for e in result.queue.entries] == [
        r.hypothesis.hypothesis_id for r in result.ranked
    ]


def test_contradiction_count_matches_the_findings() -> None:
    result = analyse(_rich())
    contradictory = [f for f in result.findings if f.relation == "contradictory"]
    assert result.queue.contradiction_count == len(contradictory)
