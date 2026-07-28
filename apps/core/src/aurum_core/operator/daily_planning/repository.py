"""The assembled `DailyPlanVersion`/`WatchlistEntry`/`DailyPlanningEvidence`
read models (`docs/71` §4/§6/§9) plus every insert/get/list primitive
this subpackage's own higher-level modules (`generation.py`/`priority.py`
/`comparison.py`/`timeline.py`) are built from.

**The Milestone 47/52 "fetch-all-then-filter"/"missing `.limit(1)`"
lesson is applied proactively here, from the very first line, rather
than discovered under load** (`[[aurum-test-isolation-pattern]]`
Milestone 47/52 addenda) -- every "get latest"/"get current"/"get
previous" query below is a direct, single-row `ORDER BY ... LIMIT 1`
query from the start, mirroring `capital_allocation`'s own disclosed
"proactively applied the Milestone 47 lesson before it could bite"
precedent (ADR-0050 Context).

`DailyPlanVersion` is a **global singleton, one step past the linear
"version" convention every prior module used, and identical in shape to
`capital_allocation.AllocationSet`**: exactly one "current" plan exists
platform-wide at a time (a new day's generation supersedes the prior
day's), so `version` is a single monotonic counter, not scoped per
`plan_date`. Any test fixture built from this module must therefore
never be shared as a module-level constant across test functions or
files -- build fresh, inline, per test, mirroring the now twice-
documented cross-file global-singleton gotcha.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import select

from aurum_core.operator.daily_planning.events import list_events_for_plan
from aurum_core.operator.daily_planning.lifecycle import (
    DailyPlanStatus,
    resolve_daily_plan_status,
)
from aurum_core.operator.daily_planning.models import (
    DailyPlanningEvidenceRow,
    DailyPlanVersionRow,
    WatchlistEntryRow,
)
from aurum_core.operator.db import session_scope


class DuplicateDailyPlanVersionError(ValueError):
    """Raised when `insert_daily_plan_version` is asked to create a
    `daily_plan_version_id` that already exists -- a fact, never
    silently overwritten (docs/02 P-06)."""


class DuplicateWatchlistEntryError(ValueError):
    """Raised when `insert_watchlist_entry` is asked to create a
    `watchlist_entry_id` that already exists."""


class DuplicateDailyPlanningEvidenceError(ValueError):
    """Raised when `insert_daily_planning_evidence` is asked to create a
    `daily_planning_evidence_id` that already exists."""


# --- DailyPlanVersion -------------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanVersion:
    """Frozen, assembled read model -- `status` is resolved fresh from
    `DailyPlanEventRow` (`lifecycle.resolve_daily_plan_status`), every
    other field is read verbatim from the immutable row."""

    daily_plan_version_id: str
    version: int
    status: DailyPlanStatus
    parameters_version: str
    plan_date: date
    market_outlook: str
    overall_readiness: str
    primary_focus: str
    expected_volatility: str
    research_confidence: Decimal | None
    validation_confidence: Decimal | None
    portfolio_readiness: str
    created_at: datetime


def insert_daily_plan_version(
    *,
    daily_plan_version_id: str,
    version: int,
    parameters_version: str,
    plan_date: date,
    market_outlook: str,
    overall_readiness: str,
    primary_focus: str,
    expected_volatility: str,
    research_confidence: Decimal | None,
    validation_confidence: Decimal | None,
    portfolio_readiness: str,
    created_at: datetime,
) -> None:
    with session_scope() as session:
        if session.get(DailyPlanVersionRow, daily_plan_version_id) is not None:
            raise DuplicateDailyPlanVersionError(
                f"daily plan version {daily_plan_version_id!r} already exists"
            )
        session.add(
            DailyPlanVersionRow(
                daily_plan_version_id=daily_plan_version_id,
                version=version,
                parameters_version=parameters_version,
                plan_date=plan_date,
                market_outlook=market_outlook,
                overall_readiness=overall_readiness,
                primary_focus=primary_focus,
                expected_volatility=expected_volatility,
                research_confidence=research_confidence,
                validation_confidence=validation_confidence,
                portfolio_readiness=portfolio_readiness,
                created_at=created_at,
            )
        )


def get_daily_plan_version_row(
    daily_plan_version_id: str,
) -> DailyPlanVersionRow | None:
    with session_scope() as session:
        return session.get(DailyPlanVersionRow, daily_plan_version_id)


def _status_for(daily_plan_version_id: str) -> DailyPlanStatus:
    fired = frozenset(e.kind for e in list_events_for_plan(daily_plan_version_id))
    return resolve_daily_plan_status(fired)


def assemble_daily_plan_version(daily_plan_version_id: str) -> DailyPlanVersion:
    row = get_daily_plan_version_row(daily_plan_version_id)
    if row is None:
        raise LookupError(f"no daily plan version {daily_plan_version_id!r}")
    return DailyPlanVersion(
        daily_plan_version_id=row.daily_plan_version_id,
        version=row.version,
        status=_status_for(daily_plan_version_id),
        parameters_version=row.parameters_version,
        plan_date=row.plan_date,
        market_outlook=row.market_outlook,
        overall_readiness=row.overall_readiness,
        primary_focus=row.primary_focus,
        expected_volatility=row.expected_volatility,
        research_confidence=row.research_confidence,
        validation_confidence=row.validation_confidence,
        portfolio_readiness=row.portfolio_readiness,
        created_at=row.created_at,
    )


def get_latest_daily_plan_version_number() -> int:
    """A direct, single-row query (`ORDER BY version DESC LIMIT 1`) --
    applies the Milestone 52 `get_latest_ranking_version` lesson
    (missing `.limit(1)` transfers/sorts the whole table just for
    `.first()` to discard all but one row) from the start."""
    with session_scope() as session:
        result = session.execute(
            select(DailyPlanVersionRow.version)
            .order_by(DailyPlanVersionRow.version.desc())
            .limit(1)
        ).first()
        return int(result[0]) if result is not None else 0


def get_current_daily_plan_version() -> DailyPlanVersion | None:
    """The single most-recently-generated plan version platform-wide --
    `DailyPlanVersion` is a global singleton (module docstring), so this
    is a direct `ORDER BY version DESC LIMIT 1` query, never a fetch-all
    scan (mirrors `capital_allocation.get_current_allocation_set`)."""
    with session_scope() as session:
        row = session.execute(
            select(DailyPlanVersionRow)
            .order_by(DailyPlanVersionRow.version.desc())
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        version_id = row.daily_plan_version_id
    return assemble_daily_plan_version(version_id)


def get_previous_daily_plan_version(
    version_id: str,
) -> DailyPlanVersion | None:
    """The plan version immediately preceding `version_id`'s own
    `version` number -- a direct, bounded query, used by
    `comparison.compare_daily_plans` to diff consecutive plans."""
    current_row = get_daily_plan_version_row(version_id)
    if current_row is None:
        raise LookupError(f"no daily plan version {version_id!r}")
    with session_scope() as session:
        row = session.execute(
            select(DailyPlanVersionRow)
            .where(DailyPlanVersionRow.version < current_row.version)
            .order_by(DailyPlanVersionRow.version.desc())
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        previous_id = row.daily_plan_version_id
    return assemble_daily_plan_version(previous_id)


def list_daily_plan_versions_by_date(plan_date: date) -> tuple[DailyPlanVersion, ...]:
    """Every version ever generated *for* `plan_date` (regenerations
    included) -- bounded by a single calendar day, never platform-wide."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(DailyPlanVersionRow)
                .where(DailyPlanVersionRow.plan_date == plan_date)
                .order_by(DailyPlanVersionRow.version)
            )
            .scalars()
            .all()
        )
        ids = tuple(r.daily_plan_version_id for r in rows)
    return tuple(assemble_daily_plan_version(i) for i in ids)


def list_all_daily_plan_versions() -> tuple[DailyPlanVersion, ...]:
    """Every plan version ever generated, platform-wide -- for
    `monitoring.py`'s own aggregate stats only; never called inside a
    per-item loop (the exact discipline `opportunity_ranking.monitoring`
    /`operator_intelligence`'s own `list_current_rankings()` uses)."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(DailyPlanVersionRow).order_by(DailyPlanVersionRow.version)
            )
            .scalars()
            .all()
        )
        ids = tuple(r.daily_plan_version_id for r in rows)
    return tuple(assemble_daily_plan_version(i) for i in ids)


# --- WatchlistEntry -----------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class WatchlistEntry:
    """Frozen, assembled read model -- one row per opportunity per plan
    version (`docs/71` §7's own eleven required fields)."""

    watchlist_entry_id: str
    daily_plan_version_id: str
    opportunity_id: str
    edge_id: str
    asset: str
    direction: str
    priority_rank: int
    priority_level: str
    readiness_level: str
    activation_conditions: str
    trigger_zone: str | None
    research_confidence: Decimal | None
    validation_confidence: Decimal | None
    risk_status: str
    time_sensitivity: str
    invalidation_conditions: str
    created_at: datetime


def insert_watchlist_entry(
    *,
    watchlist_entry_id: str,
    daily_plan_version_id: str,
    opportunity_id: str,
    edge_id: str,
    asset: str,
    direction: str,
    priority_rank: int,
    priority_level: str,
    readiness_level: str,
    activation_conditions: str,
    trigger_zone: str | None,
    research_confidence: Decimal | None,
    validation_confidence: Decimal | None,
    risk_status: str,
    time_sensitivity: str,
    invalidation_conditions: str,
    created_at: datetime,
) -> None:
    with session_scope() as session:
        if session.get(WatchlistEntryRow, watchlist_entry_id) is not None:
            raise DuplicateWatchlistEntryError(
                f"watchlist entry {watchlist_entry_id!r} already exists"
            )
        session.add(
            WatchlistEntryRow(
                watchlist_entry_id=watchlist_entry_id,
                daily_plan_version_id=daily_plan_version_id,
                opportunity_id=opportunity_id,
                edge_id=edge_id,
                asset=asset,
                direction=direction,
                priority_rank=priority_rank,
                priority_level=priority_level,
                readiness_level=readiness_level,
                activation_conditions=activation_conditions,
                trigger_zone=trigger_zone,
                research_confidence=research_confidence,
                validation_confidence=validation_confidence,
                risk_status=risk_status,
                time_sensitivity=time_sensitivity,
                invalidation_conditions=invalidation_conditions,
                created_at=created_at,
            )
        )


def get_watchlist_entry_row(watchlist_entry_id: str) -> WatchlistEntryRow | None:
    with session_scope() as session:
        return session.get(WatchlistEntryRow, watchlist_entry_id)


def _assemble_watchlist_entry(row: WatchlistEntryRow) -> WatchlistEntry:
    return WatchlistEntry(
        watchlist_entry_id=row.watchlist_entry_id,
        daily_plan_version_id=row.daily_plan_version_id,
        opportunity_id=row.opportunity_id,
        edge_id=row.edge_id,
        asset=row.asset,
        direction=row.direction,
        priority_rank=row.priority_rank,
        priority_level=row.priority_level,
        readiness_level=row.readiness_level,
        activation_conditions=row.activation_conditions,
        trigger_zone=row.trigger_zone,
        research_confidence=row.research_confidence,
        validation_confidence=row.validation_confidence,
        risk_status=row.risk_status,
        time_sensitivity=row.time_sensitivity,
        invalidation_conditions=row.invalidation_conditions,
        created_at=row.created_at,
    )


def assemble_watchlist_entry(watchlist_entry_id: str) -> WatchlistEntry:
    row = get_watchlist_entry_row(watchlist_entry_id)
    if row is None:
        raise LookupError(f"no watchlist entry {watchlist_entry_id!r}")
    return _assemble_watchlist_entry(row)


def list_watchlist_entries_for_plan(
    daily_plan_version_id: str,
) -> tuple[WatchlistEntry, ...]:
    """Every watchlist entry for one plan version, `priority_rank`
    ascending -- bounded by a single plan version's own (small) pool,
    never platform-wide."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(WatchlistEntryRow)
                .where(WatchlistEntryRow.daily_plan_version_id == daily_plan_version_id)
                .order_by(WatchlistEntryRow.priority_rank)
            )
            .scalars()
            .all()
        )
        return tuple(_assemble_watchlist_entry(r) for r in rows)


# --- DailyPlanningEvidence -----------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanningEvidence:
    """Frozen, assembled read model -- one provenance row per claim a
    plan version makes (`docs/71` §9's own "every explanation must
    terminate in raw evidence")."""

    daily_planning_evidence_id: str
    daily_plan_version_id: str
    evidence_type: str
    reference_id: str
    claim: str
    created_at: datetime


def insert_daily_planning_evidence(
    *,
    daily_planning_evidence_id: str,
    daily_plan_version_id: str,
    evidence_type: str,
    reference_id: str,
    claim: str,
    created_at: datetime,
) -> None:
    with session_scope() as session:
        if (
            session.get(DailyPlanningEvidenceRow, daily_planning_evidence_id)
            is not None
        ):
            raise DuplicateDailyPlanningEvidenceError(
                f"daily planning evidence {daily_planning_evidence_id!r} already exists"
            )
        session.add(
            DailyPlanningEvidenceRow(
                daily_planning_evidence_id=daily_planning_evidence_id,
                daily_plan_version_id=daily_plan_version_id,
                evidence_type=evidence_type,
                reference_id=reference_id,
                claim=claim,
                created_at=created_at,
            )
        )


def _assemble_evidence(row: DailyPlanningEvidenceRow) -> DailyPlanningEvidence:
    return DailyPlanningEvidence(
        daily_planning_evidence_id=row.daily_planning_evidence_id,
        daily_plan_version_id=row.daily_plan_version_id,
        evidence_type=row.evidence_type,
        reference_id=row.reference_id,
        claim=row.claim,
        created_at=row.created_at,
    )


def list_evidence_for_plan(
    daily_plan_version_id: str,
) -> tuple[DailyPlanningEvidence, ...]:
    """Every evidence reference for one plan version -- bounded, never
    platform-wide."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(DailyPlanningEvidenceRow)
                .where(
                    DailyPlanningEvidenceRow.daily_plan_version_id
                    == daily_plan_version_id
                )
                .order_by(DailyPlanningEvidenceRow.created_at)
            )
            .scalars()
            .all()
        )
        return tuple(_assemble_evidence(r) for r in rows)
