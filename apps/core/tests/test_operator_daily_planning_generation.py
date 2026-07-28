"""`operator.daily_planning.generation` tests -- DB-dependent. Requires
a real Postgres with migrations applied.

**`DailyPlanVersion` is a global singleton** (`repository.py` Context)
-- every governance chain and every generated plan here is built fresh,
inline, within the one test function that checks it immediately
afterward, never a module-level fixture, mirroring
`[[aurum-test-isolation-pattern]]`'s own Milestone 50/52 addenda.
`build_real_governance_chain` is reused directly from
`support.operator_intelligence_fixtures` -- `daily_planning`'s own
`gather_daily_planning_facts` reads through the identical
`capital_allocation`/`risk_governance`/`decision_authorization`/
`opportunity_ranking`/`edge_lifecycle`/`validation_science` tables that
helper already populates.
"""

from datetime import UTC, datetime, timedelta

import pytest

from aurum_core.operator.daily_planning.facts import DailyPlanningEvidenceInput
from aurum_core.operator.daily_planning.generation import generate_daily_plan
from aurum_core.operator.daily_planning.repository import (
    get_current_daily_plan_version,
    get_latest_daily_plan_version_number,
)
from support.daily_planning_fixtures import make_macro_event
from support.operator_intelligence_fixtures import build_real_governance_chain


def test_generate_daily_plan_full_chain_end_to_end() -> None:
    """One comprehensive test, one fresh inline governance chain --
    generation persists a `DailyPlanVersion` row, one `WatchlistEntry`
    per allocated opportunity, and multiple `DailyPlanningEvidence`
    rows, all consistent with the underlying chain."""
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at)
    latest_before = get_latest_daily_plan_version_number()

    macro_event = make_macro_event(scheduled_at=at + timedelta(hours=1))
    evidence = DailyPlanningEvidenceInput(
        macro_events=(macro_event,),
        opportunity_assets={chain["opportunity_id"]: "XAU/USD"},
        opportunity_directions={chain["opportunity_id"]: "long"},
    )

    result = generate_daily_plan(plan_date=at.date(), at=at, evidence=evidence)

    assert result.daily_plan_version.version == latest_before + 1
    assert result.daily_plan_version.status == "generated"
    assert result.daily_plan_version.plan_date == at.date()
    assert result.daily_plan_version.overall_readiness

    assert len(result.watchlist_entries) == 1
    entry = result.watchlist_entries[0]
    assert entry.opportunity_id == chain["opportunity_id"]
    assert entry.edge_id == chain["edge_id"]
    assert entry.asset == "XAU/USD"
    assert entry.direction == "long"
    assert (
        entry.daily_plan_version_id == result.daily_plan_version.daily_plan_version_id
    )

    evidence_types = {e.evidence_type for e in result.evidence}
    assert "opportunity_ranking" in evidence_types
    assert "validation_study" in evidence_types
    assert "risk_review" in evidence_types
    assert "decision" in evidence_types
    assert "macro_event" in evidence_types

    current = get_current_daily_plan_version()
    assert current is not None
    assert (
        current.daily_plan_version_id == result.daily_plan_version.daily_plan_version_id
    )


def test_generate_daily_plan_minimal_chain_no_validation_or_decision() -> None:
    """A second, distinct fresh inline chain -- `validate=False,
    publish=False` produces a plan with no validation/decision evidence
    rows and a lower readiness level."""
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at, validate=False, publish=False)

    result = generate_daily_plan(plan_date=at.date(), at=at)

    assert len(result.watchlist_entries) == 1
    entry = result.watchlist_entries[0]
    assert entry.opportunity_id == chain["opportunity_id"]
    assert entry.validation_confidence is None

    evidence_types = {e.evidence_type for e in result.evidence}
    assert "validation_study" not in evidence_types
    assert "decision" not in evidence_types

    assert result.daily_plan_version.overall_readiness in (
        "limited",
        "not_ready",
    )


def test_generate_daily_plan_explicit_id_used_verbatim() -> None:
    at = datetime.now(UTC)
    build_real_governance_chain(at=at, validate=False, publish=False)
    explicit_id = f"explicit-{at.timestamp()}"
    result = generate_daily_plan(
        plan_date=at.date(), at=at, daily_plan_version_id=explicit_id
    )
    assert result.daily_plan_version.daily_plan_version_id == explicit_id


def test_generate_daily_plan_raises_for_naive_datetime() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        generate_daily_plan(
            plan_date=datetime(2024, 1, 1).date(), at=datetime(2024, 1, 1)
        )
