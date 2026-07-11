"""Opportunity Ranking Engine (Milestone 5) — "the heart of Project
Aurum": compares every validation-accepted candidate across every
strategy and either publishes exactly one, or produces No Trade. Never
publishes more than one candidate at once, and never forces a trade.

The task explicitly warns: "Do NOT invent production weights." A
weighted linear composite score over dimensions as different as
reward:risk, strategy health, and news risk would require assigning
each dimension a numeric importance nobody has research-validated yet
— that number would be fabricated the moment it was written down. This
engine instead uses a **deterministic tie-break chain**: an ordered
list of comparisons, each derived from a real, already-meaningful
field (never an invented number), applied lexicographically. "Which
criterion outranks which" is itself a configuration choice (this
module's ordering is `RANKING_POLICY_VERSION`'s v0 baseline) but it
never manufactures a false-precision score — it only ever says "prefer
A over B when A's own field is objectively better," which is the same
kind of judgement a `sorted(key=..., reverse=True)` call always makes.

Criteria, in priority order (v0 baseline — see `RANKING_POLICY_VERSION`):
1. strategy validation_status (registry's own promotion ladder: champion
   > challenger > shadow > validated > registered/not_yet_validated >
   rejected/retired/rolled_back/insufficient_evidence)
2. strategy health_state (healthy > watch — degraded/suspended never
   reach here; `pipeline.eligibility` already excludes them)
3. planned reward:risk multiple (the candidate's own entry/stop/target
   — real, derived, never fabricated)
4. absence of an active news event (a soft, non-gating preference —
   `pipeline.validation` already hard-gates strategies that declare
   `required_news_context`; this is a secondary preference for every
   candidate, gated or not)
5. historical similarity score — **always `None`/neutral this
   milestone**. `research.similarity` (Milestone 5) is real
   infrastructure, but `pipeline` cannot import `research` (docs/03 §4
   import matrix is one-directional: research -> pipeline, never the
   reverse), so no live ranking run has a similarity score to consult.
   This is an honest absence, not a fabricated neutral-means-good claim
   — it simply never discriminates between candidates today.
6. earliest `evaluation_time` (deterministic, not "better," just a
   fixed convention: the older opportunity was seen first)
7. `setup_id` string ordering (final, purely mechanical tie-break —
   guarantees a strict total order so there is always exactly one
   winner, never an arbitrary/unstable pick)

One Best Opportunity Policy: every candidate that survives
`pipeline.validation` still passes through three more gates here before
ranking even begins — staleness (re-checked against the ranking-time
clock, since some time may have passed since validation),  duplicate
suppression (defensive re-check: two survivors should never share a
`setup_id`), and leg supersession (two survivors sharing a `leg_key`
are the same underlying opportunity re-derived by different strategies
or cycles — only the best-ranked one continues). Whatever remains is
ranked; rank 1 is published, everything else — regardless of direction,
regardless of which strategy proposed it — is marked `superseded`.
Nothing is silently dropped: every candidate's fate (`published`,
`superseded`, `suppressed_duplicate`, `stale`) and reason codes are
returned, mirroring `pipeline.validation`'s "nothing disappears".
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Literal

from aurum_core.common.time import require_utc
from aurum_core.pipeline.candidates import EvaluatedSetupCandidate

RANKING_POLICY_VERSION = "v0-deterministic-tiebreak-baseline"

RankingOutcomeStatus = Literal[
    "published", "superseded", "suppressed_duplicate", "stale"
]

_VALIDATION_STATUS_RANK: dict[str, int] = {
    "champion": 6,
    "challenger": 5,
    "shadow": 4,
    "validated": 3,
    "registered": 2,
    "not_yet_validated": 1,
    "insufficient_evidence": 0,
    "rejected": 0,
    "retired": 0,
    "rolled_back": 0,
}
_HEALTH_RANK: dict[str, int] = {"healthy": 2, "watch": 1, "degraded": 0, "suspended": 0}


@dataclass(frozen=True, slots=True, kw_only=True)
class RankingCandidateInput:
    """One validation-accepted candidate plus the extra, already-fetched
    context ranking needs to score it (this engine fetches nothing
    itself — same convention as `pipeline.eligibility`/`.validation`)."""

    evaluated: EvaluatedSetupCandidate
    validation_status: str
    health_state: str
    news_in_blackout: bool
    historical_similarity_score: Decimal | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class RankedCandidate:
    setup_id: str
    strategy_id: str
    strategy_version: str
    direction: str
    status: RankingOutcomeStatus
    rank: int | None
    reason_codes: tuple[str, ...]

    def __post_init__(self) -> None:
        if len(self.reason_codes) == 0:
            raise ValueError("reason_codes must contain at least one entry")


@dataclass(frozen=True, slots=True, kw_only=True)
class OpportunityRankingResult:
    ranking_policy_version: str
    evaluation_time: datetime
    ranked_candidates: tuple[RankedCandidate, ...]
    winner: RankedCandidate | None
    no_trade_reason_codes: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        require_utc(self.evaluation_time, field_name="evaluation_time")
        if self.winner is None and len(self.no_trade_reason_codes) == 0:
            raise ValueError(
                "no_trade_reason_codes must be populated when winner is None"
            )
        if self.winner is not None and len(self.no_trade_reason_codes) != 0:
            raise ValueError("no_trade_reason_codes must be empty when a winner exists")


def _sort_key(
    item: RankingCandidateInput,
) -> tuple[int, int, Decimal, int, Decimal, float, str]:
    reward_risk = item.evaluated.raw.planned_r_multiple
    similarity = (
        item.historical_similarity_score
        if item.historical_similarity_score is not None
        else Decimal(0)
    )
    return (
        _VALIDATION_STATUS_RANK.get(item.validation_status, 0),
        _HEALTH_RANK.get(item.health_state, 0),
        reward_risk,
        0 if item.news_in_blackout else 1,
        similarity,
        -item.evaluated.evaluation_time.timestamp(),
        item.evaluated.setup_id,
    )


def rank_opportunities(
    *, candidates: Sequence[RankingCandidateInput], evaluation_time: datetime
) -> OpportunityRankingResult:
    require_utc(evaluation_time, field_name="evaluation_time")

    ranked: list[RankedCandidate] = []
    survivors: list[RankingCandidateInput] = []

    # Stage 1: staleness, re-checked against the ranking-time clock.
    for item in candidates:
        if item.evaluated.expiry < evaluation_time:
            ranked.append(
                RankedCandidate(
                    setup_id=item.evaluated.setup_id,
                    strategy_id=item.evaluated.strategy_id,
                    strategy_version=item.evaluated.strategy_version,
                    direction=item.evaluated.direction,
                    status="stale",
                    rank=None,
                    reason_codes=("EXPIRED_BEFORE_RANKING",),
                )
            )
        else:
            survivors.append(item)

    # Stage 2: defensive duplicate suppression by setup_id.
    best_by_setup_id: dict[str, RankingCandidateInput] = {}
    for item in survivors:
        setup_id = item.evaluated.setup_id
        current_best = best_by_setup_id.get(setup_id)
        if current_best is None or _sort_key(item) > _sort_key(current_best):
            best_by_setup_id[setup_id] = item
    duplicates = [
        item
        for item in survivors
        if best_by_setup_id[item.evaluated.setup_id] is not item
    ]
    for item in duplicates:
        ranked.append(
            RankedCandidate(
                setup_id=item.evaluated.setup_id,
                strategy_id=item.evaluated.strategy_id,
                strategy_version=item.evaluated.strategy_version,
                direction=item.evaluated.direction,
                status="suppressed_duplicate",
                rank=None,
                reason_codes=("DUPLICATE_SETUP_AT_RANKING",),
            )
        )
    survivors = list(best_by_setup_id.values())

    # Stage 3: leg supersession — same underlying opportunity, keep the
    # best-ranked instance only.
    best_by_leg_key: dict[tuple[str, str, str], RankingCandidateInput] = {}
    ungrouped: list[RankingCandidateInput] = []
    for item in survivors:
        leg_key = item.evaluated.leg_key
        if leg_key is None:
            ungrouped.append(item)
            continue
        current_best = best_by_leg_key.get(leg_key)
        if current_best is None or _sort_key(item) > _sort_key(current_best):
            best_by_leg_key[leg_key] = item
    grouped_survivors = list(best_by_leg_key.values())
    superseded = [
        item
        for item in survivors
        if item.evaluated.leg_key is not None
        and best_by_leg_key[item.evaluated.leg_key] is not item
    ]
    for item in superseded:
        ranked.append(
            RankedCandidate(
                setup_id=item.evaluated.setup_id,
                strategy_id=item.evaluated.strategy_id,
                strategy_version=item.evaluated.strategy_version,
                direction=item.evaluated.direction,
                status="superseded",
                rank=None,
                reason_codes=("SUPERSEDED_BY_LEG",),
            )
        )
    survivors = ungrouped + grouped_survivors

    # Stage 4: final deterministic ranking — rank 1 is published, every
    # other survivor is superseded regardless of direction or strategy.
    survivors.sort(key=_sort_key, reverse=True)
    winner: RankedCandidate | None = None
    for position, item in enumerate(survivors, start=1):
        status: RankingOutcomeStatus = "published" if position == 1 else "superseded"
        reason_codes = ("BEST_RANKED",) if position == 1 else ("LOWER_RANKED",)
        entry = RankedCandidate(
            setup_id=item.evaluated.setup_id,
            strategy_id=item.evaluated.strategy_id,
            strategy_version=item.evaluated.strategy_version,
            direction=item.evaluated.direction,
            status=status,
            rank=position,
            reason_codes=reason_codes,
        )
        ranked.append(entry)
        if position == 1:
            winner = entry

    no_trade_reason_codes: tuple[str, ...] = (
        () if winner is not None else ("NO_SURVIVING_CANDIDATES",)
    )
    return OpportunityRankingResult(
        ranking_policy_version=RANKING_POLICY_VERSION,
        evaluation_time=evaluation_time,
        ranked_candidates=tuple(ranked),
        winner=winner,
        no_trade_reason_codes=no_trade_reason_codes,
    )
