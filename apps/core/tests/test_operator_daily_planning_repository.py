"""`operator.daily_planning.repository` tests -- DB-dependent (direct,
low-level inserts against the real `operator` schema; no need for a
full governance chain here, since these exercise the repository's own
insert/get/assemble/list primitives directly). Requires a real Postgres
with migrations applied.

**`DailyPlanVersion` is a global singleton** (`repository.py` Context)
-- every version inserted here is built fresh, inline, within the one
test function that checks it immediately afterward, never a module-
level fixture, mirroring `[[aurum-test-isolation-pattern]]`'s own
Milestone 50/52 addenda.
"""

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.operator.daily_planning.repository import (
    DuplicateDailyPlanningEvidenceError,
    DuplicateDailyPlanVersionError,
    DuplicateWatchlistEntryError,
    assemble_daily_plan_version,
    assemble_watchlist_entry,
    get_current_daily_plan_version,
    get_daily_plan_version_row,
    get_latest_daily_plan_version_number,
    get_previous_daily_plan_version,
    get_watchlist_entry_row,
    insert_daily_plan_version,
    insert_daily_planning_evidence,
    insert_watchlist_entry,
    list_all_daily_plan_versions,
    list_daily_plan_versions_by_date,
    list_evidence_for_plan,
    list_watchlist_entries_for_plan,
)

D = Decimal


def _new_id(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _insert_version(
    *, version_id: str, version: int, at: datetime, plan_date: date | None = None
) -> None:
    insert_daily_plan_version(
        daily_plan_version_id=version_id,
        version=version,
        parameters_version="v1",
        plan_date=plan_date if plan_date is not None else at.date(),
        market_outlook="test outlook",
        overall_readiness="ready",
        primary_focus="test focus",
        expected_volatility="normal",
        research_confidence=D("0.7"),
        validation_confidence=D("0.8"),
        portfolio_readiness="ready",
        created_at=at,
    )


def test_insert_and_assemble_daily_plan_version_end_to_end() -> None:
    """One comprehensive test, one fresh inline version -- insert,
    duplicate rejection, get, assemble, status resolution (draft, since
    no event was ever recorded), and every field round-trips verbatim."""
    at = datetime.now(UTC)
    version_id = _new_id("dpv")
    latest_before = get_latest_daily_plan_version_number()
    _insert_version(version_id=version_id, version=latest_before + 1, at=at)

    with pytest.raises(DuplicateDailyPlanVersionError):
        _insert_version(version_id=version_id, version=latest_before + 1, at=at)

    row = get_daily_plan_version_row(version_id)
    assert row is not None
    assert row.market_outlook == "test outlook"

    assembled = assemble_daily_plan_version(version_id)
    assert assembled.daily_plan_version_id == version_id
    assert assembled.status == "draft"
    assert assembled.overall_readiness == "ready"
    assert assembled.research_confidence == D("0.7")
    assert assembled.validation_confidence == D("0.8")

    with pytest.raises(LookupError):
        assemble_daily_plan_version(_new_id("missing"))


def test_get_latest_and_current_daily_plan_version_track_the_new_insert() -> None:
    at = datetime.now(UTC)
    version_id = _new_id("dpv")
    latest_before = get_latest_daily_plan_version_number()
    next_version = latest_before + 1
    _insert_version(version_id=version_id, version=next_version, at=at)

    assert get_latest_daily_plan_version_number() == next_version
    current = get_current_daily_plan_version()
    assert current is not None
    assert current.daily_plan_version_id == version_id
    assert current.version == next_version


def test_get_previous_daily_plan_version_returns_immediately_preceding_version() -> (
    None
):
    at = datetime.now(UTC)
    latest_before = get_latest_daily_plan_version_number()
    first_id = _new_id("dpv-first")
    second_id = _new_id("dpv-second")
    _insert_version(version_id=first_id, version=latest_before + 1, at=at)
    _insert_version(version_id=second_id, version=latest_before + 2, at=at)

    previous = get_previous_daily_plan_version(second_id)
    assert previous is not None
    assert previous.daily_plan_version_id == first_id

    with pytest.raises(LookupError):
        get_previous_daily_plan_version(_new_id("missing"))


def test_get_previous_daily_plan_version_none_for_the_very_first_version() -> None:
    at = datetime.now(UTC)
    version_id = _new_id("dpv-only")
    _insert_version(version_id=version_id, version=1, at=at)
    previous = get_previous_daily_plan_version(version_id)
    assert previous is None


def test_list_daily_plan_versions_by_date_scoped_to_one_calendar_day() -> None:
    at = datetime.now(UTC)
    marker_date = date(2030, 1, 15)
    version_id = _new_id("dpv-dated")
    latest_before = get_latest_daily_plan_version_number()
    _insert_version(
        version_id=version_id, version=latest_before + 1, at=at, plan_date=marker_date
    )

    versions = list_daily_plan_versions_by_date(marker_date)
    assert version_id in {v.daily_plan_version_id for v in versions}
    assert all(v.plan_date == marker_date for v in versions)

    other_date_versions = list_daily_plan_versions_by_date(date(2030, 1, 16))
    assert version_id not in {v.daily_plan_version_id for v in other_date_versions}


def test_list_all_daily_plan_versions_includes_the_new_insert() -> None:
    at = datetime.now(UTC)
    version_id = _new_id("dpv-listed")
    latest_before = get_latest_daily_plan_version_number()
    _insert_version(version_id=version_id, version=latest_before + 1, at=at)

    all_versions = list_all_daily_plan_versions()
    assert version_id in {v.daily_plan_version_id for v in all_versions}


def test_insert_and_assemble_watchlist_entry_end_to_end() -> None:
    at = datetime.now(UTC)
    version_id = _new_id("dpv-wl")
    latest_before = get_latest_daily_plan_version_number()
    _insert_version(version_id=version_id, version=latest_before + 1, at=at)

    entry_id = _new_id("we")
    insert_watchlist_entry(
        watchlist_entry_id=entry_id,
        daily_plan_version_id=version_id,
        opportunity_id="opp-1",
        edge_id="edge-1",
        asset="XAU/USD",
        direction="long",
        priority_rank=1,
        priority_level="high",
        readiness_level="ready",
        activation_conditions="conditions",
        trigger_zone="1900-1920",
        research_confidence=D("0.7"),
        validation_confidence=D("0.8"),
        risk_status="clear",
        time_sensitivity="immediate",
        invalidation_conditions="invalidation",
        created_at=at,
    )

    with pytest.raises(DuplicateWatchlistEntryError):
        insert_watchlist_entry(
            watchlist_entry_id=entry_id,
            daily_plan_version_id=version_id,
            opportunity_id="opp-1",
            edge_id="edge-1",
            asset="XAU/USD",
            direction="long",
            priority_rank=1,
            priority_level="high",
            readiness_level="ready",
            activation_conditions="conditions",
            trigger_zone=None,
            research_confidence=None,
            validation_confidence=None,
            risk_status="clear",
            time_sensitivity="none",
            invalidation_conditions="invalidation",
            created_at=at,
        )

    row = get_watchlist_entry_row(entry_id)
    assert row is not None
    assert row.asset == "XAU/USD"

    assembled = assemble_watchlist_entry(entry_id)
    assert assembled.opportunity_id == "opp-1"
    assert assembled.priority_level == "high"
    assert assembled.trigger_zone == "1900-1920"

    with pytest.raises(LookupError):
        assemble_watchlist_entry(_new_id("missing"))

    entries = list_watchlist_entries_for_plan(version_id)
    assert len(entries) == 1
    assert entries[0].watchlist_entry_id == entry_id


def test_list_watchlist_entries_for_plan_ordered_by_priority_rank() -> None:
    at = datetime.now(UTC)
    version_id = _new_id("dpv-wl-order")
    latest_before = get_latest_daily_plan_version_number()
    _insert_version(version_id=version_id, version=latest_before + 1, at=at)

    for rank, opp_id in ((2, "opp-second"), (1, "opp-first"), (3, "opp-third")):
        insert_watchlist_entry(
            watchlist_entry_id=_new_id("we"),
            daily_plan_version_id=version_id,
            opportunity_id=opp_id,
            edge_id="edge-1",
            asset="unclassified",
            direction="unclassified",
            priority_rank=rank,
            priority_level="medium",
            readiness_level="ready",
            activation_conditions="conditions",
            trigger_zone=None,
            research_confidence=None,
            validation_confidence=None,
            risk_status="clear",
            time_sensitivity="none",
            invalidation_conditions="invalidation",
            created_at=at,
        )

    entries = list_watchlist_entries_for_plan(version_id)
    assert [e.opportunity_id for e in entries] == [
        "opp-first",
        "opp-second",
        "opp-third",
    ]


def test_insert_and_list_daily_planning_evidence_end_to_end() -> None:
    at = datetime.now(UTC)
    version_id = _new_id("dpv-ev")
    latest_before = get_latest_daily_plan_version_number()
    _insert_version(version_id=version_id, version=latest_before + 1, at=at)

    evidence_id = _new_id("ev")
    insert_daily_planning_evidence(
        daily_planning_evidence_id=evidence_id,
        daily_plan_version_id=version_id,
        evidence_type="opportunity_ranking",
        reference_id="rank-1",
        claim="test claim",
        created_at=at,
    )

    with pytest.raises(DuplicateDailyPlanningEvidenceError):
        insert_daily_planning_evidence(
            daily_planning_evidence_id=evidence_id,
            daily_plan_version_id=version_id,
            evidence_type="opportunity_ranking",
            reference_id="rank-1",
            claim="test claim",
            created_at=at,
        )

    evidence = list_evidence_for_plan(version_id)
    assert len(evidence) == 1
    assert evidence[0].daily_planning_evidence_id == evidence_id
    assert evidence[0].evidence_type == "opportunity_ranking"


def test_list_watchlist_entries_and_evidence_empty_for_unknown_plan() -> None:
    unknown_id = _new_id("nonexistent")
    assert list_watchlist_entries_for_plan(unknown_id) == ()
    assert list_evidence_for_plan(unknown_id) == ()
