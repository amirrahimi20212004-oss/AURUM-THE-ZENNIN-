"""Opportunity-ranking monitoring queries (`docs/63` §8, ADR-0047).
All queries here read already-persisted `OpportunityRanking`/
`OpportunityRankingHistory` rows -- no new statistics, no ML, no
optimisation, purely deterministic aggregation.
"""

from collections import Counter
from dataclasses import dataclass
from decimal import Decimal

from aurum_core.research.opportunity_ranking import repository


def list_highest_ranked_opportunities(
    limit: int,
) -> tuple[repository.OpportunityRanking, ...]:
    """`docs/63` §8: the top `limit` entries of the current ranking
    pass, by `rank` ascending."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    return repository.list_current_rankings()[:limit]


def list_lowest_ranked_opportunities(
    limit: int,
) -> tuple[repository.OpportunityRanking, ...]:
    """`docs/63` §8: the bottom `limit` entries of the current ranking
    pass, by `rank` descending."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    current = repository.list_current_rankings()
    return tuple(reversed(current))[:limit]


def list_largest_score_changes(
    limit: int,
) -> tuple[repository.OpportunityRankingHistory, ...]:
    """`docs/63` §8: the `OpportunityRankingHistory` rows from the
    single most recent ranking pass, ordered by
    `|new_overall_score - previous_overall_score|` descending."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    latest_version = repository.get_latest_ranking_version()
    if latest_version == 0:
        return ()
    history = repository.list_all_ranking_history_for_version(latest_version)
    ordered = sorted(
        history,
        key=lambda h: abs(h.new_overall_score - h.previous_overall_score),
        reverse=True,
    )
    return tuple(ordered[:limit])


def compute_average_score() -> Decimal | None:
    """`docs/63` §8: the mean `overall_score` across the current
    ranking pass -- `None` when no ranking pass has ever run."""
    current = repository.list_current_rankings()
    if not current:
        return None
    total = sum((r.overall_score for r in current), Decimal(0))
    return total / Decimal(len(current))


def compute_opportunity_status_distribution() -> dict[str, int]:
    """`docs/63` §8: count of opportunities per status, across all
    opportunities regardless of ranking pass -- unlike the other
    distribution queries below, `pending`/`archived` opportunities never
    appear in any ranking pass at all, so this cannot be scoped to the
    current pass."""
    counts: Counter[str] = Counter(
        o.status for o in repository.list_all_opportunities()
    )
    return dict(counts)


@dataclass(frozen=True, slots=True, kw_only=True)
class ScoreDistribution:
    minimum: Decimal
    maximum: Decimal
    mean: Decimal
    stdev: Decimal
    sample_count: int


def compute_confidence_distribution() -> ScoreDistribution | None:
    """`docs/63` §8: min/max/mean/population-stdev of `confidence`
    across the current ranking pass -- `None` when no ranking pass has
    ever run."""
    current = repository.list_current_rankings()
    if not current:
        return None
    scores = [r.confidence for r in current]
    count = len(scores)
    mean = sum(scores, Decimal(0)) / Decimal(count)
    variance = sum(((s - mean) ** 2 for s in scores), Decimal(0)) / Decimal(count)
    return ScoreDistribution(
        minimum=min(scores),
        maximum=max(scores),
        mean=mean,
        stdev=variance.sqrt(),
        sample_count=count,
    )


def compute_regime_distribution() -> dict[str, int]:
    """`docs/63` §8: count per `regime_context` across the current
    ranking pass -- opportunities with no regime context are counted
    under the literal key `"unknown"`."""
    current = repository.list_current_rankings()
    counts: Counter[str] = Counter()
    for ranking in current:
        opportunity = repository.assemble_opportunity(ranking.opportunity_id)
        counts[opportunity.regime_context or "unknown"] += 1
    return dict(counts)


def compute_ranking_stability() -> Decimal | None:
    """`docs/63` §8: the mean absolute rank delta across the
    `OpportunityRankingHistory` rows produced by the single most recent
    ranking pass -- `None` when no such rows exist yet (the first-ever
    pass, or a pass with no overlap against its own predecessor)."""
    latest_version = repository.get_latest_ranking_version()
    if latest_version == 0:
        return None
    history = repository.list_all_ranking_history_for_version(latest_version)
    if not history:
        return None
    total = sum(
        (Decimal(abs(h.new_rank - h.previous_rank)) for h in history), Decimal(0)
    )
    return total / Decimal(len(history))
