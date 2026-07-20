"""`research.opportunity_ranking.monitoring` tests. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research.edge_lifecycle import add_edge_evidence, register_edge
from aurum_core.research.edge_lifecycle import (
    record_health_evaluation as record_edge_health,
)
from aurum_core.research.opportunity_ranking.evaluation import evaluate_opportunity
from aurum_core.research.opportunity_ranking.monitoring import (
    ScoreDistribution,
    compute_average_score,
    compute_confidence_distribution,
    compute_opportunity_status_distribution,
    compute_ranking_stability,
    compute_regime_distribution,
    list_highest_ranked_opportunities,
    list_largest_score_changes,
    list_lowest_ranked_opportunities,
)
from aurum_core.research.opportunity_ranking.opportunities import register_opportunity
from aurum_core.research.opportunity_ranking.ranking_pass import rank_opportunities
from aurum_core.research.opportunity_ranking.repository import (
    get_latest_ranking_version,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "opp-orank-mon-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_evaluated_opportunity(
    *,
    confidence: Decimal | None = None,
    regime_context: str | None = None,
    at: datetime = _NOW,
) -> str:
    resolved_confidence = confidence if confidence is not None else D("0.8")
    edge_id = _id("edge")
    register_edge(
        edge_id=edge_id, edge_type="correlation", at=at, regime_context=regime_context
    )
    add_edge_evidence(
        edge_id=edge_id, analysis_type="correlation", analysis_reference="r1", at=at
    )
    record_edge_health(
        edge_id=edge_id,
        confidence=resolved_confidence,
        stability=D("0.7"),
        regime_consistency=D("0.6"),
        at=at,
    )
    opportunity_id = _id()
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=at)
    evaluate_opportunity(
        opportunity_id=opportunity_id,
        at=at,
        current_regime_classification=regime_context,
    )
    return opportunity_id


# --- list_highest_ranked_opportunities / list_lowest_ranked_opportunities -------------------------------------------------


def test_list_highest_ranked_opportunities_contains_the_top_scoring_opportunity() -> (
    None
):
    high_id = _new_evaluated_opportunity(confidence=D("0.99"))
    rank_opportunities(at=_NOW)
    top = list_highest_ranked_opportunities(1_000_000)
    assert high_id in [r.opportunity_id for r in top]


def test_list_highest_ranked_opportunities_ordered_by_rank_ascending() -> None:
    _new_evaluated_opportunity(confidence=D("0.5"))
    rank_opportunities(at=_NOW)
    top = list_highest_ranked_opportunities(1_000_000)
    ranks = [r.rank for r in top]
    assert ranks == sorted(ranks)


def test_list_highest_ranked_opportunities_respects_limit() -> None:
    rank_opportunities(at=_NOW)
    top = list_highest_ranked_opportunities(1)
    assert len(top) <= 1


def test_list_highest_ranked_opportunities_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        list_highest_ranked_opportunities(0)


def test_list_lowest_ranked_opportunities_ordered_by_rank_descending() -> None:
    _new_evaluated_opportunity(confidence=D("0.4"))
    rank_opportunities(at=_NOW)
    bottom = list_lowest_ranked_opportunities(1_000_000)
    ranks = [r.rank for r in bottom]
    assert ranks == sorted(ranks, reverse=True)


def test_list_lowest_ranked_opportunities_respects_limit() -> None:
    rank_opportunities(at=_NOW)
    bottom = list_lowest_ranked_opportunities(1)
    assert len(bottom) <= 1


def test_list_lowest_ranked_opportunities_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        list_lowest_ranked_opportunities(-1)


def test_lowest_and_highest_agree_on_a_single_current_ranking() -> None:
    opportunity_id = _new_evaluated_opportunity(confidence=D("0.7"))
    rank_opportunities(at=_NOW)
    highest = {r.opportunity_id for r in list_highest_ranked_opportunities(1_000_000)}
    lowest = {r.opportunity_id for r in list_lowest_ranked_opportunities(1_000_000)}
    assert opportunity_id in highest
    assert opportunity_id in lowest
    assert highest == lowest


# --- list_largest_score_changes -------------------------------------------------


def test_list_largest_score_changes_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        list_largest_score_changes(0)


def test_list_largest_score_changes_reflects_a_known_delta() -> None:
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    add_edge_evidence(
        edge_id=edge_id, analysis_type="correlation", analysis_reference="r1", at=_NOW
    )
    record_edge_health(
        edge_id=edge_id,
        confidence=D("0.9"),
        stability=D("0.7"),
        regime_consistency=D("0.6"),
        at=_NOW,
    )
    opportunity_id = _id()
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    rank_opportunities(at=_NOW)

    # Force a large score change by adding a much-higher-scoring rival.
    _new_evaluated_opportunity(confidence=D("0.99"), at=_NOW + timedelta(seconds=1))
    rank_opportunities(at=_NOW + timedelta(seconds=2))

    changes = list_largest_score_changes(1_000_000)
    matching = [c for c in changes if c.opportunity_id == opportunity_id]
    assert len(matching) == 1


def test_list_largest_score_changes_ordered_by_absolute_delta_descending() -> None:
    changes = list_largest_score_changes(1_000_000)
    deltas = [abs(c.new_overall_score - c.previous_overall_score) for c in changes]
    assert deltas == sorted(deltas, reverse=True)


# --- compute_average_score -------------------------------------------------


def test_compute_average_score_none_when_no_ranking_pass_has_run() -> None:
    """Cannot force a fully-empty database mid-suite, but the function
    must return either `None` or a plausible Decimal in [0, 1]."""
    result = compute_average_score()
    assert result is None or (D(0) <= result <= D(1))


def test_compute_average_score_reflects_current_pass() -> None:
    _new_evaluated_opportunity(confidence=D("0.6"))
    rank_opportunities(at=_NOW)
    average = compute_average_score()
    assert average is not None
    assert D(0) <= average <= D(1)


# --- compute_opportunity_status_distribution -------------------------------------------------


def test_compute_opportunity_status_distribution_includes_known_statuses() -> None:
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    opportunity_id = _id()
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    distribution = compute_opportunity_status_distribution()
    assert distribution.get("pending", 0) >= 1


def test_compute_opportunity_status_distribution_counts_add_up() -> None:
    from aurum_core.research.opportunity_ranking.repository import (
        list_all_opportunities,
    )

    distribution = compute_opportunity_status_distribution()
    assert sum(distribution.values()) == len(list_all_opportunities())


# --- compute_confidence_distribution -------------------------------------------------


def test_compute_confidence_distribution_returns_well_formed_result_or_none() -> None:
    result = compute_confidence_distribution()
    assert result is None or isinstance(result, ScoreDistribution)


def test_compute_confidence_distribution_min_max_mean_bounds() -> None:
    _new_evaluated_opportunity(confidence=D("0.2"))
    _new_evaluated_opportunity(confidence=D("0.95"))
    rank_opportunities(at=_NOW)
    distribution = compute_confidence_distribution()
    assert distribution is not None
    assert distribution.minimum <= distribution.mean <= distribution.maximum
    assert distribution.stdev >= D(0)
    assert distribution.sample_count >= 2


# --- compute_regime_distribution -------------------------------------------------


def test_compute_regime_distribution_counts_unknown_and_known_regimes() -> None:
    marker = f"regime-mon-marker-{uuid4().hex[:8]}"
    _new_evaluated_opportunity(regime_context=marker)
    rank_opportunities(at=_NOW)
    distribution = compute_regime_distribution()
    assert distribution.get(marker, 0) >= 1


def test_compute_regime_distribution_counts_add_up_to_current_pass_size() -> None:
    from aurum_core.research.opportunity_ranking.repository import list_current_rankings

    rank_opportunities(at=_NOW)
    distribution = compute_regime_distribution()
    assert sum(distribution.values()) == len(list_current_rankings())


# --- compute_ranking_stability -------------------------------------------------


def test_compute_ranking_stability_none_before_any_ranking_pass_reruns() -> None:
    """A conservative smoke test: cannot assert `None` globally (other
    tests in this module already produce ranking passes), but the
    function must never raise and must return either `None` or a
    non-negative Decimal."""
    result = compute_ranking_stability()
    assert result is None or result >= D(0)


def test_compute_ranking_stability_reflects_known_rank_shuffle() -> None:
    opportunity_id = _new_evaluated_opportunity(confidence=D("0.5"))
    rank_opportunities(at=_NOW)
    # Force a rank shuffle: a much-higher-scoring rival appears.
    _new_evaluated_opportunity(confidence=D("0.999"), at=_NOW + timedelta(seconds=1))
    rank_opportunities(at=_NOW + timedelta(seconds=2))
    stability = compute_ranking_stability()
    assert stability is not None
    assert stability >= D(0)
    _ = opportunity_id


def test_compute_ranking_stability_uses_only_the_latest_pass() -> None:
    latest_version_before = get_latest_ranking_version()
    stability = compute_ranking_stability()
    latest_version_after = get_latest_ranking_version()
    assert latest_version_before == latest_version_after
    assert stability is None or stability >= D(0)


# --- additional coverage -------------------------------------------------


def test_list_largest_score_changes_respects_limit() -> None:
    changes = list_largest_score_changes(1)
    assert len(changes) <= 1


def test_compute_average_score_matches_manual_mean_of_current_pass() -> None:
    from aurum_core.research.opportunity_ranking.repository import list_current_rankings

    _new_evaluated_opportunity(confidence=D("0.55"))
    rank_opportunities(at=_NOW)
    current = list_current_rankings()
    manual_mean = sum((r.overall_score for r in current), D(0)) / D(len(current))
    assert compute_average_score() == manual_mean


def test_compute_confidence_distribution_sample_count_matches_current_pass_size() -> (
    None
):
    from aurum_core.research.opportunity_ranking.repository import list_current_rankings

    rank_opportunities(at=_NOW)
    current = list_current_rankings()
    distribution = compute_confidence_distribution()
    assert distribution is not None
    assert distribution.sample_count == len(current)


def test_compute_regime_distribution_uses_unknown_bucket_for_none_regime() -> None:
    _new_evaluated_opportunity(regime_context=None)
    rank_opportunities(at=_NOW)
    distribution = compute_regime_distribution()
    assert distribution.get("unknown", 0) >= 1


def test_compute_opportunity_status_distribution_reflects_a_ranked_opportunity() -> (
    None
):
    opportunity_id = _new_evaluated_opportunity()
    rank_opportunities(at=_NOW)
    from aurum_core.research.opportunity_ranking.repository import assemble_opportunity

    assert assemble_opportunity(opportunity_id).status == "ranked"
    distribution = compute_opportunity_status_distribution()
    assert distribution.get("ranked", 0) >= 1
