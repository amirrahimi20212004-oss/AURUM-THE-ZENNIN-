"""Hypothesis Ranking (`docs/74` §8, ADR-0058) -- the five evidence
dimensions Milestone 56 names, scored transparently.

Built entirely on the generic `scoring.py` primitive, so the same
"score, but say what fed it" machinery serves any future prioritisation
capability in this package without being copied out of here.

Ranking never filters. A low-scoring hypothesis is ranked last, not
removed -- the milestone requires that hypotheses are never silently
discarded, and that applies as much to ranking as to duplicate
detection.

Ties are broken by `hypothesis_id`, which is a content address, so two
equally-scored hypotheses always order the same way across processes.
Without an explicit tiebreak, `sorted` would preserve input order and
the ranking would inherit whatever order generation happened to produce.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.hypothesis_generation.hypotheses import CandidateHypothesis
from aurum_core.hypothesis_generation.observations import MarketObservation
from aurum_core.hypothesis_generation.scoring import (
    ScoreBreakdown,
    combine,
    make_component,
    ratio,
)

_WEIGHTS: dict[str, Decimal] = {
    "supporting_observations": Decimal("3"),
    "historical_consistency": Decimal("2"),
    "feature_stability": Decimal("2"),
    "regime_applicability": Decimal("1"),
    "confidence": Decimal("2"),
}
"""The five dimensions the milestone names, with explicit weights.
Stated here as data rather than buried in the scoring function so the
whole ranking policy is readable in one place -- and so a reviewer can
disagree with a weight without reading any code."""

_OBSERVATION_TARGET = 10
"""The supporting-observation count at which that component saturates.
Beyond it, more observations reflect how much data the caller supplied
rather than how good the idea is."""

_FEATURE_TARGET = 3
_REGIME_TARGET = 3


@dataclass(frozen=True, slots=True, kw_only=True)
class RankedHypothesis:
    """One hypothesis with its rank and full score breakdown. The
    breakdown travels with the rank so a rank can never be reported
    without its justification."""

    rank: int
    hypothesis: CandidateHypothesis
    breakdown: ScoreBreakdown

    @property
    def score(self) -> Decimal:
        return self.breakdown.total


def _consistency_value(
    hypothesis: CandidateHypothesis, observations: tuple[MarketObservation, ...]
) -> tuple[Decimal, str]:
    """Historical consistency: of the observations this hypothesis rests
    on, what fraction point the same way?

    A hypothesis built from observations that contradict each other is
    less consistent than one built from observations that agree, and the
    fraction says exactly that.
    """
    referenced = tuple(
        o
        for o in observations
        if f"{o.domain}:{o.subject}@{o.observed_at.isoformat()}"
        in hypothesis.supporting_observations
    )
    directional = tuple(
        o for o in referenced if o.direction in ("strengthening", "weakening")
    )
    if not directional:
        return Decimal("0"), "No directional observations to check consistency against."
    strengthening = sum(1 for o in directional if o.direction == "strengthening")
    dominant = max(strengthening, len(directional) - strengthening)
    value = ratio(dominant, len(directional))
    return value, (
        f"{dominant} of {len(directional)} directional observation(s) agree."
    )


def score_hypothesis(
    hypothesis: CandidateHypothesis,
    *,
    observations: tuple[MarketObservation, ...] = (),
) -> ScoreBreakdown:
    """`docs/74` §8. The five named dimensions, each individually
    explained."""
    observation_value = ratio(
        len(hypothesis.supporting_observations), _OBSERVATION_TARGET
    )
    consistency_value, consistency_note = _consistency_value(hypothesis, observations)
    feature_value = ratio(len(hypothesis.originating_features), _FEATURE_TARGET)
    regime_value = ratio(len(hypothesis.affected_assets), _REGIME_TARGET)

    return combine(
        (
            make_component(
                name="supporting_observations",
                value=observation_value,
                weight=_WEIGHTS["supporting_observations"],
                explanation=(
                    f"{len(hypothesis.supporting_observations)} supporting "
                    f"observation(s) against a target of {_OBSERVATION_TARGET}."
                ),
            ),
            make_component(
                name="historical_consistency",
                value=consistency_value,
                weight=_WEIGHTS["historical_consistency"],
                explanation=consistency_note,
            ),
            make_component(
                name="feature_stability",
                value=feature_value,
                weight=_WEIGHTS["feature_stability"],
                explanation=(
                    f"{len(hypothesis.originating_features)} originating "
                    f"feature(s) against a target of {_FEATURE_TARGET}."
                ),
            ),
            make_component(
                name="regime_applicability",
                value=regime_value,
                weight=_WEIGHTS["regime_applicability"],
                explanation=(
                    f"{len(hypothesis.affected_assets)} affected asset(s) "
                    f"against a target of {_REGIME_TARGET}."
                ),
            ),
            make_component(
                name="confidence",
                value=hypothesis.confidence,
                weight=_WEIGHTS["confidence"],
                explanation=(
                    f"Generation confidence {hypothesis.confidence} "
                    f"({hypothesis.generation_reason})"
                ),
            ),
        )
    )


def rank_hypotheses(
    hypotheses: tuple[CandidateHypothesis, ...],
    *,
    observations: tuple[MarketObservation, ...] = (),
) -> tuple[RankedHypothesis, ...]:
    """`docs/74` §8. Highest score first; ties broken by
    `hypothesis_id` so the order is stable across processes.

    Nothing is filtered (module docstring). Ranks are 1-based and
    contiguous.
    """
    scored = [(score_hypothesis(h, observations=observations), h) for h in hypotheses]
    scored.sort(key=lambda pair: (-pair[0].total, pair[1].hypothesis_id))
    return tuple(
        RankedHypothesis(rank=index + 1, hypothesis=hypothesis, breakdown=breakdown)
        for index, (breakdown, hypothesis) in enumerate(scored)
    )


def top_hypotheses(
    ranked: tuple[RankedHypothesis, ...], *, limit: int
) -> tuple[RankedHypothesis, ...]:
    """`docs/74` §8. A view, not a filter -- the full ranking remains
    available to the caller."""
    if limit < 0:
        raise ValueError("limit must not be negative")
    return ranked[:limit]
