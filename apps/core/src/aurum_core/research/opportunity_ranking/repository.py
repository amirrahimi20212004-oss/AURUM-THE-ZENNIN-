"""The assembled `Opportunity`/`OpportunityScore`/`OpportunityRanking`/
`OpportunityRankingHistory`/`OpportunityLifecycleEvent` read models
(`docs/63` §4/§7). `Opportunity` mirrors `edge_lifecycle.Edge`'s own
"immutable row + fields resolved fresh from the event log" assembly,
using the same monotonic-status-index technique (ADR-0047 Context).
`OpportunityScore`/`OpportunityRanking`/`OpportunityRankingHistory` are
all plain immutable rows -- none has a lifecycle diagram of its own.
`OpportunityLifecycleEvent` is the public, assembled form of the same
append-only log `events.py` writes to.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.research.db import session_scope
from aurum_core.research.opportunity_ranking.events import list_events_for_opportunity
from aurum_core.research.opportunity_ranking.lifecycle import OpportunityStatus
from aurum_core.research.opportunity_ranking.models import (
    OpportunityRankingHistoryRow,
    OpportunityRankingRow,
    OpportunityRow,
    OpportunityScoreRow,
)


class DuplicateOpportunityError(ValueError):
    """Raised when `insert_opportunity` is asked to create an
    `opportunity_id` that already exists -- a fact, never silently
    overwritten (docs/02 P-06)."""


class DuplicateOpportunityScoreError(ValueError):
    """Raised when `insert_opportunity_score` is asked to create an
    `opportunity_score_id` that already exists."""


class DuplicateOpportunityRankingError(ValueError):
    """Raised when `insert_opportunity_ranking` is asked to create an
    `opportunity_ranking_id` that already exists."""


class DuplicateOpportunityRankingHistoryError(ValueError):
    """Raised when `insert_opportunity_ranking_history` is asked to
    create an `opportunity_ranking_history_id` that already exists."""


_STATUS_BY_INDEX: dict[int, OpportunityStatus] = {
    0: "pending",
    1: "evaluated",
    2: "ranked",
    3: "superseded",
    4: "archived",
}

_EVENT_KIND_TO_INDEX: dict[str, int] = {
    "OpportunityEvaluated": 1,
    "OpportunityRanked": 2,
    "OpportunitySuperseded": 3,
    "OpportunityArchived": 4,
}


def _components_to_decimal(raw: dict[str, Any]) -> dict[str, Decimal]:
    return {key: Decimal(value) for key, value in raw.items()}


def _components_to_str(components: dict[str, Decimal]) -> dict[str, str]:
    return {key: str(value) for key, value in components.items()}


@dataclass(frozen=True, slots=True, kw_only=True)
class Opportunity:
    opportunity_id: str
    edge_id: str
    regime_context: str | None
    status: OpportunityStatus
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class OpportunityScore:
    opportunity_score_id: str
    opportunity_id: str
    components: dict[str, Decimal]
    weights: dict[str, Decimal]
    overall_score: Decimal
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class OpportunityRanking:
    opportunity_ranking_id: str
    opportunity_id: str
    edge_id: str
    rank: int
    overall_score: Decimal
    confidence: Decimal
    ranking_version: int
    evaluation_timestamp: datetime
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class OpportunityRankingHistory:
    opportunity_ranking_history_id: str
    opportunity_id: str
    previous_opportunity_ranking_id: str
    new_opportunity_ranking_id: str
    previous_rank: int
    new_rank: int
    previous_overall_score: Decimal
    new_overall_score: Decimal
    new_ranking_version: int
    recorded_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class OpportunityLifecycleEvent:
    opportunity_id: str
    kind: str
    payload: dict[str, Any]
    recorded_at: datetime


# --- Opportunity -------------------------------------------------


def insert_opportunity(
    *,
    opportunity_id: str,
    edge_id: str,
    regime_context: str | None,
    created_at: datetime,
) -> None:
    if not opportunity_id.strip():
        raise ValueError("opportunity_id must be a non-empty string")
    if not edge_id.strip():
        raise ValueError("edge_id must be a non-empty string")
    if regime_context is not None and not regime_context.strip():
        raise ValueError("regime_context must be a non-empty string if supplied")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(OpportunityRow, opportunity_id) is not None:
            raise DuplicateOpportunityError(
                f"opportunity_id {opportunity_id!r} already exists"
            )
        session.add(
            OpportunityRow(
                opportunity_id=opportunity_id,
                edge_id=edge_id,
                regime_context=regime_context,
                created_at=created_at,
            )
        )


def get_opportunity_row(opportunity_id: str) -> OpportunityRow | None:
    with session_scope() as session:
        return session.get(OpportunityRow, opportunity_id)


def assemble_opportunity(opportunity_id: str) -> Opportunity:
    row = get_opportunity_row(opportunity_id)
    if row is None:
        raise LookupError(f"no opportunity {opportunity_id!r}")
    events = list_events_for_opportunity(opportunity_id)

    status_index = 0
    for event in events:
        index = _EVENT_KIND_TO_INDEX.get(event.kind)
        if index is not None:
            status_index = max(status_index, index)
    status: OpportunityStatus = _STATUS_BY_INDEX[status_index]

    return Opportunity(
        opportunity_id=row.opportunity_id,
        edge_id=row.edge_id,
        regime_context=row.regime_context,
        status=status,
        created_at=row.created_at,
    )


def _list_all_opportunity_ids() -> tuple[str, ...]:
    with session_scope() as session:
        rows = (
            session.execute(select(OpportunityRow).order_by(OpportunityRow.created_at))
            .scalars()
            .all()
        )
        return tuple(row.opportunity_id for row in rows)


def list_all_opportunities() -> tuple[Opportunity, ...]:
    """Every registered opportunity, oldest first -- the shared base
    every other status/monitoring query filters or sorts from."""
    return tuple(assemble_opportunity(oid) for oid in _list_all_opportunity_ids())


def list_opportunities_by_status(status: OpportunityStatus) -> tuple[Opportunity, ...]:
    return tuple(o for o in list_all_opportunities() if o.status == status)


def list_opportunities_by_edge(edge_id: str) -> tuple[Opportunity, ...]:
    """`docs/63` §7: "Retrieve Opportunities by Edge"."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(OpportunityRow)
                .where(OpportunityRow.edge_id == edge_id)
                .order_by(OpportunityRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.opportunity_id for row in rows)
    return tuple(assemble_opportunity(oid) for oid in ids)


def list_opportunities_by_regime(regime_context: str) -> tuple[Opportunity, ...]:
    """`docs/63` §7: "Retrieve Opportunities by Regime"."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(OpportunityRow)
                .where(OpportunityRow.regime_context == regime_context)
                .order_by(OpportunityRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.opportunity_id for row in rows)
    return tuple(assemble_opportunity(oid) for oid in ids)


def get_current_opportunity_for_edge(
    *, edge_id: str, exclude_opportunity_id: str | None = None
) -> Opportunity | None:
    """The single non-superseded/non-archived opportunity most recently
    created for `edge_id`, if any -- used by `evaluate_opportunity` to
    find whichever opportunity a new evaluation should supersede."""
    current = [
        o
        for o in list_opportunities_by_edge(edge_id)
        if o.status in ("evaluated", "ranked")
        and o.opportunity_id != exclude_opportunity_id
    ]
    if not current:
        return None
    return max(current, key=lambda o: o.created_at)


def list_opportunity_lifecycle_events(
    opportunity_id: str,
) -> tuple[OpportunityLifecycleEvent, ...]:
    events = list_events_for_opportunity(opportunity_id)
    return tuple(
        OpportunityLifecycleEvent(
            opportunity_id=event.opportunity_id,
            kind=event.kind,
            payload=event.payload,
            recorded_at=event.recorded_at,
        )
        for event in events
    )


# --- OpportunityScore -------------------------------------------------


def insert_opportunity_score(
    *,
    opportunity_score_id: str,
    opportunity_id: str,
    components: dict[str, Decimal],
    weights: dict[str, Decimal],
    overall_score: Decimal,
    created_at: datetime,
) -> None:
    if not opportunity_score_id.strip():
        raise ValueError("opportunity_score_id must be a non-empty string")
    if not components:
        raise ValueError("components must be non-empty")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(OpportunityScoreRow, opportunity_score_id) is not None:
            raise DuplicateOpportunityScoreError(
                f"opportunity_score_id {opportunity_score_id!r} already exists"
            )
        session.add(
            OpportunityScoreRow(
                opportunity_score_id=opportunity_score_id,
                opportunity_id=opportunity_id,
                components=_components_to_str(components),
                weights=_components_to_str(weights),
                overall_score=overall_score,
                created_at=created_at,
            )
        )


def get_opportunity_score_row(
    opportunity_score_id: str,
) -> OpportunityScoreRow | None:
    with session_scope() as session:
        return session.get(OpportunityScoreRow, opportunity_score_id)


def assemble_opportunity_score(opportunity_score_id: str) -> OpportunityScore:
    row = get_opportunity_score_row(opportunity_score_id)
    if row is None:
        raise LookupError(f"no opportunity score {opportunity_score_id!r}")
    return OpportunityScore(
        opportunity_score_id=row.opportunity_score_id,
        opportunity_id=row.opportunity_id,
        components=_components_to_decimal(row.components),
        weights=_components_to_decimal(row.weights),
        overall_score=row.overall_score,
        created_at=row.created_at,
    )


def get_opportunity_score_for_opportunity(
    opportunity_id: str,
) -> OpportunityScore | None:
    """Exactly one `OpportunityScore` is ever recorded per opportunity
    (`evaluate_opportunity` only ever runs once, from `pending`) --
    returns `None` if it has not been evaluated yet."""
    with session_scope() as session:
        row = session.execute(
            select(OpportunityScoreRow).where(
                OpportunityScoreRow.opportunity_id == opportunity_id
            )
        ).scalar_one_or_none()
        if row is None:
            return None
        score_id = row.opportunity_score_id
    return assemble_opportunity_score(score_id)


# --- OpportunityRanking -------------------------------------------------


def insert_opportunity_ranking(
    *,
    opportunity_ranking_id: str,
    opportunity_id: str,
    edge_id: str,
    rank: int,
    overall_score: Decimal,
    confidence: Decimal,
    ranking_version: int,
    evaluation_timestamp: datetime,
    created_at: datetime,
) -> None:
    if not opportunity_ranking_id.strip():
        raise ValueError("opportunity_ranking_id must be a non-empty string")
    if rank < 1:
        raise ValueError(f"rank must be at least 1, got {rank}")
    if ranking_version < 1:
        raise ValueError(f"ranking_version must be at least 1, got {ranking_version}")
    require_utc(evaluation_timestamp, field_name="evaluation_timestamp")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(OpportunityRankingRow, opportunity_ranking_id) is not None:
            raise DuplicateOpportunityRankingError(
                f"opportunity_ranking_id {opportunity_ranking_id!r} already exists"
            )
        session.add(
            OpportunityRankingRow(
                opportunity_ranking_id=opportunity_ranking_id,
                opportunity_id=opportunity_id,
                edge_id=edge_id,
                rank=rank,
                overall_score=overall_score,
                confidence=confidence,
                ranking_version=ranking_version,
                evaluation_timestamp=evaluation_timestamp,
                created_at=created_at,
            )
        )


def get_opportunity_ranking_row(
    opportunity_ranking_id: str,
) -> OpportunityRankingRow | None:
    with session_scope() as session:
        return session.get(OpportunityRankingRow, opportunity_ranking_id)


def assemble_opportunity_ranking(opportunity_ranking_id: str) -> OpportunityRanking:
    row = get_opportunity_ranking_row(opportunity_ranking_id)
    if row is None:
        raise LookupError(f"no opportunity ranking {opportunity_ranking_id!r}")
    return OpportunityRanking(
        opportunity_ranking_id=row.opportunity_ranking_id,
        opportunity_id=row.opportunity_id,
        edge_id=row.edge_id,
        rank=row.rank,
        overall_score=row.overall_score,
        confidence=row.confidence,
        ranking_version=row.ranking_version,
        evaluation_timestamp=row.evaluation_timestamp,
        created_at=row.created_at,
    )


def list_ranking_snapshots(opportunity_id: str) -> tuple[OpportunityRanking, ...]:
    """`docs/63` §7: "Retrieve Historical Rankings" -- every ranking-pass
    row ever produced for one opportunity, ordered by `ranking_version`."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(OpportunityRankingRow)
                .where(OpportunityRankingRow.opportunity_id == opportunity_id)
                .order_by(OpportunityRankingRow.ranking_version)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.opportunity_ranking_id for row in rows)
    return tuple(assemble_opportunity_ranking(rid) for rid in ids)


def get_latest_ranking_for_opportunity(
    opportunity_id: str,
) -> OpportunityRanking | None:
    """A direct, single-row query (`ORDER BY ranking_version DESC LIMIT
    1`) -- deliberately not `list_ranking_snapshots(...)[-1]`, which
    fetches and assembles an opportunity's *entire* ranking-pass
    history just to discard all but the last row. `rank_opportunities`
    calls this once per eligible opportunity on every pass, so its own
    cost must stay O(1) in the opportunity's accumulated history depth,
    not O(history) -- the prior implementation made every ranking pass
    more expensive than the last, compounding without bound across the
    shared persistent test database's own accumulated history (a real,
    found-and-fixed performance bug, Milestone 47)."""
    with session_scope() as session:
        row = session.execute(
            select(OpportunityRankingRow)
            .where(OpportunityRankingRow.opportunity_id == opportunity_id)
            .order_by(OpportunityRankingRow.ranking_version.desc())
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        ranking_id = row.opportunity_ranking_id
    return assemble_opportunity_ranking(ranking_id)


def get_latest_ranking_version() -> int:
    """`ranking_version` is indexed -- an explicit `.limit(1)` lets
    Postgres stop after the first row of a backward index scan instead
    of materialising and transferring every row just for `.first()` to
    discard all but one client-side. Same class of fix as
    `get_latest_ranking_for_opportunity`'s own Milestone 47 lesson,
    applied here because this function is called once per queued task
    by `autonomous_orchestrator.queue_management`'s own priority-scoring
    pass, and its own cost was compounding with the platform's
    accumulated ranking-pass history exactly the same way."""
    with session_scope() as session:
        result = session.execute(
            select(OpportunityRankingRow.ranking_version)
            .order_by(OpportunityRankingRow.ranking_version.desc())
            .limit(1)
        ).first()
        return int(result[0]) if result is not None else 0


def list_current_rankings() -> tuple[OpportunityRanking, ...]:
    """`docs/63` §7: "Retrieve Ranked Opportunities" -- the full ordered
    leaderboard from the single most recent ranking pass, `rank`
    ascending. Empty if no ranking pass has ever run."""
    latest_version = get_latest_ranking_version()
    if latest_version == 0:
        return ()
    with session_scope() as session:
        rows = (
            session.execute(
                select(OpportunityRankingRow)
                .where(OpportunityRankingRow.ranking_version == latest_version)
                .order_by(OpportunityRankingRow.rank)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.opportunity_ranking_id for row in rows)
    return tuple(assemble_opportunity_ranking(rid) for rid in ids)


def get_current_ranking_for_opportunity(
    opportunity_id: str,
) -> OpportunityRanking | None:
    """A direct, single-row query scoped to the *current* ranking pass
    only (`ranking_version == get_latest_ranking_version()`) -- the
    per-opportunity analogue of `list_current_rankings()`, without that
    function's own O(every currently-ranked opportunity) cost. Returns
    `None` both when no ranking pass has ever run and when this specific
    opportunity was not included in the most recent pass (e.g. archived
    since), exactly matching what a caller filtering `list_current_rankings()`
    for this `opportunity_id` would have found -- deliberately distinct
    from `get_latest_ranking_for_opportunity`, which returns this
    opportunity's own latest ranking row regardless of which pass it
    came from, and would silently surface a stale rank for an opportunity
    no longer part of the current pass."""
    latest_version = get_latest_ranking_version()
    if latest_version == 0:
        return None
    with session_scope() as session:
        row = session.execute(
            select(OpportunityRankingRow)
            .where(
                OpportunityRankingRow.opportunity_id == opportunity_id,
                OpportunityRankingRow.ranking_version == latest_version,
            )
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        ranking_id = row.opportunity_ranking_id
    return assemble_opportunity_ranking(ranking_id)


def list_opportunities_by_confidence(
    minimum_confidence: Decimal,
) -> tuple[Opportunity, ...]:
    """`docs/63` §7: "Retrieve Opportunities by Confidence" -- filters
    the current ranking pass by `confidence`, descending. Opportunities
    outside the current pass are excluded (there is nothing to compare
    against `minimum_confidence`)."""
    results: list[tuple[Decimal, Opportunity]] = []
    for ranking in list_current_rankings():
        if ranking.confidence >= minimum_confidence:
            results.append(
                (ranking.confidence, assemble_opportunity(ranking.opportunity_id))
            )
    results.sort(key=lambda item: item[0], reverse=True)
    return tuple(opportunity for _, opportunity in results)


# --- OpportunityRankingHistory -------------------------------------------------


def insert_opportunity_ranking_history(
    *,
    opportunity_ranking_history_id: str,
    opportunity_id: str,
    previous_opportunity_ranking_id: str,
    new_opportunity_ranking_id: str,
    previous_rank: int,
    new_rank: int,
    previous_overall_score: Decimal,
    new_overall_score: Decimal,
    new_ranking_version: int,
    recorded_at: datetime,
) -> None:
    if not opportunity_ranking_history_id.strip():
        raise ValueError("opportunity_ranking_history_id must be a non-empty string")
    require_utc(recorded_at, field_name="recorded_at")
    with session_scope() as session:
        if (
            session.get(OpportunityRankingHistoryRow, opportunity_ranking_history_id)
            is not None
        ):
            raise DuplicateOpportunityRankingHistoryError(
                f"opportunity_ranking_history_id "
                f"{opportunity_ranking_history_id!r} already exists"
            )
        session.add(
            OpportunityRankingHistoryRow(
                opportunity_ranking_history_id=opportunity_ranking_history_id,
                opportunity_id=opportunity_id,
                previous_opportunity_ranking_id=previous_opportunity_ranking_id,
                new_opportunity_ranking_id=new_opportunity_ranking_id,
                previous_rank=previous_rank,
                new_rank=new_rank,
                previous_overall_score=previous_overall_score,
                new_overall_score=new_overall_score,
                new_ranking_version=new_ranking_version,
                recorded_at=recorded_at,
            )
        )


def get_opportunity_ranking_history_row(
    opportunity_ranking_history_id: str,
) -> OpportunityRankingHistoryRow | None:
    with session_scope() as session:
        return session.get(OpportunityRankingHistoryRow, opportunity_ranking_history_id)


def assemble_opportunity_ranking_history(
    opportunity_ranking_history_id: str,
) -> OpportunityRankingHistory:
    row = get_opportunity_ranking_history_row(opportunity_ranking_history_id)
    if row is None:
        raise LookupError(
            f"no opportunity ranking history {opportunity_ranking_history_id!r}"
        )
    return OpportunityRankingHistory(
        opportunity_ranking_history_id=row.opportunity_ranking_history_id,
        opportunity_id=row.opportunity_id,
        previous_opportunity_ranking_id=row.previous_opportunity_ranking_id,
        new_opportunity_ranking_id=row.new_opportunity_ranking_id,
        previous_rank=row.previous_rank,
        new_rank=row.new_rank,
        previous_overall_score=row.previous_overall_score,
        new_overall_score=row.new_overall_score,
        new_ranking_version=row.new_ranking_version,
        recorded_at=row.recorded_at,
    )


def list_opportunity_ranking_history(
    opportunity_id: str,
) -> tuple[OpportunityRankingHistory, ...]:
    """`docs/63` §7: "Retrieve Ranking History" -- the denormalized
    rank/score delta log for one opportunity, ordered by
    `new_ranking_version`. Distinct from `list_ranking_snapshots`
    ("Retrieve Historical Rankings") -- ADR-0047 Context."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(OpportunityRankingHistoryRow)
                .where(OpportunityRankingHistoryRow.opportunity_id == opportunity_id)
                .order_by(OpportunityRankingHistoryRow.new_ranking_version)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.opportunity_ranking_history_id for row in rows)
    return tuple(assemble_opportunity_ranking_history(hid) for hid in ids)


def list_all_ranking_history_for_version(
    ranking_version: int,
) -> tuple[OpportunityRankingHistory, ...]:
    """Every `OpportunityRankingHistory` row produced by one specific
    ranking pass -- used by `compute_ranking_stability`."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(OpportunityRankingHistoryRow).where(
                    OpportunityRankingHistoryRow.new_ranking_version == ranking_version
                )
            )
            .scalars()
            .all()
        )
        ids = tuple(row.opportunity_ranking_history_id for row in rows)
    return tuple(assemble_opportunity_ranking_history(hid) for hid in ids)


__all__ = [
    "DuplicateOpportunityError",
    "DuplicateOpportunityRankingError",
    "DuplicateOpportunityRankingHistoryError",
    "DuplicateOpportunityScoreError",
    "Opportunity",
    "OpportunityLifecycleEvent",
    "OpportunityRanking",
    "OpportunityRankingHistory",
    "OpportunityScore",
    "assemble_opportunity",
    "assemble_opportunity_ranking",
    "assemble_opportunity_ranking_history",
    "assemble_opportunity_score",
    "get_current_opportunity_for_edge",
    "get_latest_ranking_for_opportunity",
    "get_latest_ranking_version",
    "get_opportunity_ranking_history_row",
    "get_opportunity_ranking_row",
    "get_opportunity_row",
    "get_opportunity_score_for_opportunity",
    "get_opportunity_score_row",
    "insert_opportunity",
    "insert_opportunity_ranking",
    "insert_opportunity_ranking_history",
    "insert_opportunity_score",
    "list_all_opportunities",
    "list_all_ranking_history_for_version",
    "list_current_rankings",
    "list_opportunities_by_confidence",
    "list_opportunities_by_edge",
    "list_opportunities_by_regime",
    "list_opportunities_by_status",
    "list_opportunity_lifecycle_events",
    "list_opportunity_ranking_history",
    "list_ranking_snapshots",
]
