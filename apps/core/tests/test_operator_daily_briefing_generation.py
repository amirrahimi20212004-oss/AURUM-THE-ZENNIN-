"""`operator.daily_briefing.generation` tests -- DB-dependent. Requires
a real Postgres with migrations applied.

The briefing layer owns no schema of its own (ADR-0056), so these tests
exist to prove the **wiring**: that reading a genuinely persisted plan
and briefing it end to end produces the same artefact the pure tests
already characterise in depth. Everything else about this subpackage is
covered without a DB round-trip, which is why there are so few tests
here relative to the milestone's total.

`DailyPlanVersion` is a global singleton (`daily_planning.repository`
Context) -- every governance chain and plan below is built fresh,
inline, inside the one test that uses it, never as a module-level
fixture, per `[[aurum-test-isolation-pattern]]`'s own Milestone 50/52/53
addenda.
"""

from datetime import UTC, datetime, timedelta

import pytest

from aurum_core.operator.daily_briefing.generation import (
    gather_briefing_inputs,
    generate_current_daily_briefing,
    generate_daily_briefing,
    render_daily_briefing,
)
from aurum_core.operator.daily_briefing.renderers import (
    KNOWN_BRIEFING_FORMATS,
    RENDERER_VERSION,
    UnknownBriefingFormatError,
    render,
)
from aurum_core.operator.daily_planning.comparison import compare_daily_plans
from aurum_core.operator.daily_planning.explanation import explain_daily_plan
from aurum_core.operator.daily_planning.facts import DailyPlanningEvidenceInput
from aurum_core.operator.daily_planning.generation import generate_daily_plan
from aurum_core.operator.operator_intelligence.snapshot import build_operator_snapshot
from support.daily_briefing_parsers import parse_json, parse_markdown, parse_text
from support.daily_planning_fixtures import make_macro_event
from support.operator_intelligence_fixtures import build_real_governance_chain


def test_generate_daily_briefing_end_to_end() -> None:
    """One comprehensive test over one fresh inline governance chain:
    a real plan is generated, briefed, and every section is checked
    against the persisted plan it came from."""
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at)
    evidence = DailyPlanningEvidenceInput(
        macro_events=(make_macro_event(scheduled_at=at + timedelta(hours=1)),),
        opportunity_assets={chain["opportunity_id"]: "XAU/USD"},
        opportunity_directions={chain["opportunity_id"]: "long"},
        trigger_zones={chain["opportunity_id"]: "2380-2395"},
    )
    plan_result = generate_daily_plan(plan_date=at.date(), at=at, evidence=evidence)
    plan_id = plan_result.daily_plan_version.daily_plan_version_id

    briefing = generate_daily_briefing(plan_id, at=at, evidence=evidence)

    assert briefing.audit.daily_plan_version_id == plan_id
    assert briefing.audit.generated_at == at
    assert briefing.audit.renderer_version == RENDERER_VERSION
    assert briefing.audit.briefing_id.startswith("brf-")
    assert briefing.plan_date == at.date()
    assert briefing.plan_status == "generated"
    assert briefing.plan_version == plan_result.daily_plan_version.version

    assert briefing.watchlist.total_count == len(plan_result.watchlist_entries)
    entry = briefing.watchlist.entries[0]
    assert entry.opportunity_id == chain["opportunity_id"]
    assert entry.asset == "XAU/USD"
    assert entry.direction == "long"
    assert entry.trigger_zone == "2380-2395"

    assert len(briefing.market_overview.scenarios) == 5
    assert briefing.macro_agenda.total_count == 1
    assert briefing.explanation_summary.why
    assert briefing.changes.narrative

    artefact_kinds = {a.kind for a in briefing.audit.source_artefacts}
    assert "daily_plan_version" in artefact_kinds
    assert "operator_snapshot" in artefact_kinds
    assert "watchlist_entry" in artefact_kinds
    assert "daily_planning_evidence" in artefact_kinds


def test_generate_daily_briefing_matches_its_own_inputs() -> None:
    """A second fresh chain: the briefing equals what
    `gather_briefing_inputs` plus the pure builder would produce, so the
    DB-touching wrapper adds no logic of its own."""
    at = datetime.now(UTC)
    build_real_governance_chain(at=at, validate=False, publish=False)
    plan_id = generate_daily_plan(
        plan_date=at.date(), at=at
    ).daily_plan_version.daily_plan_version_id

    inputs = gather_briefing_inputs(plan_id, at=at)
    assert inputs.plan.daily_plan_version.daily_plan_version_id == plan_id
    assert inputs.comparison == compare_daily_plans(plan_id)
    assert inputs.explanation == explain_daily_plan(plan_id)

    briefing = generate_daily_briefing(plan_id, at=at)
    assert briefing.explanation_summary.why == inputs.explanation.why
    assert briefing.changes.narrative == inputs.comparison.narrative


def test_generate_daily_briefing_with_a_supplied_snapshot() -> None:
    """A third fresh chain: passing the snapshot the caller already
    holds enriches the market overview without rebuilding it."""
    at = datetime.now(UTC)
    build_real_governance_chain(at=at)
    plan_id = generate_daily_plan(
        plan_date=at.date(), at=at
    ).daily_plan_version.daily_plan_version_id

    snapshot = build_operator_snapshot(as_of=at)
    briefing = generate_daily_briefing(plan_id, at=at, operator_snapshot=snapshot)

    assert briefing.market_overview.market_readiness_level == (
        snapshot.readiness.market.level
    )
    assert briefing.audit.operator_snapshot_id.endswith(at.isoformat())


def test_generate_current_daily_briefing_briefs_the_latest_plan() -> None:
    """A fourth fresh chain: the convenience entry point resolves the
    current plan version itself."""
    at = datetime.now(UTC)
    build_real_governance_chain(at=at)
    plan_id = generate_daily_plan(
        plan_date=at.date(), at=at
    ).daily_plan_version.daily_plan_version_id

    briefing = generate_current_daily_briefing(at=at)

    assert briefing is not None
    assert briefing.audit.daily_plan_version_id == plan_id


def test_render_daily_briefing_produces_equivalent_output_in_every_format() -> None:
    """A fifth fresh chain, and the only end-to-end renderer-equivalence
    check against genuinely persisted data -- the pure equivalence suite
    covers the branch matrix."""
    at = datetime.now(UTC)
    build_real_governance_chain(at=at)
    plan_id = generate_daily_plan(
        plan_date=at.date(), at=at
    ).daily_plan_version.daily_plan_version_id

    briefing = generate_daily_briefing(plan_id, at=at)
    markdown = render_daily_briefing(plan_id, at=at, fmt="markdown")

    assert markdown == render(briefing, fmt="markdown")
    assert parse_markdown(markdown) == parse_text(render(briefing, fmt="text"))
    assert parse_markdown(markdown) == parse_json(render(briefing, fmt="json"))


def test_render_daily_briefing_rejects_an_unknown_format() -> None:
    at = datetime.now(UTC)
    build_real_governance_chain(at=at, validate=False, publish=False)
    plan_id = generate_daily_plan(
        plan_date=at.date(), at=at
    ).daily_plan_version.daily_plan_version_id

    with pytest.raises(UnknownBriefingFormatError):
        render_daily_briefing(plan_id, at=at, fmt="html")


def test_generate_daily_briefing_raises_for_an_unknown_plan() -> None:
    with pytest.raises(LookupError):
        generate_daily_briefing("dpv-does-not-exist", at=datetime.now(UTC))


def test_generate_daily_briefing_raises_for_a_naive_datetime() -> None:
    """`require_utc` fires ahead of the first read, so a naive `at`
    surfaces even for a plan id that does not exist -- otherwise the
    `LookupError` would mask the real bug (`generation.py` docstring)."""
    with pytest.raises(ValueError, match="timezone-aware"):
        generate_daily_briefing("dpv-any", at=datetime(2024, 1, 1))


def test_gather_briefing_inputs_raises_for_a_naive_datetime() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        gather_briefing_inputs("dpv-any", at=datetime(2024, 1, 1))


def test_generate_current_daily_briefing_raises_for_a_naive_datetime() -> None:
    """`build_current_daily_plan` reaches `require_utc` through its own
    fact gathering, so this entry point rejects a naive instant too."""
    with pytest.raises(ValueError, match="timezone-aware"):
        generate_current_daily_briefing(at=datetime(2024, 1, 1))


def test_known_formats_all_render_against_a_real_plan() -> None:
    """A sixth fresh chain -- every registered format really works end
    to end, not only against hand-built fixtures."""
    at = datetime.now(UTC)
    build_real_governance_chain(at=at, validate=False, publish=False)
    plan_id = generate_daily_plan(
        plan_date=at.date(), at=at
    ).daily_plan_version.daily_plan_version_id

    for fmt in KNOWN_BRIEFING_FORMATS:
        assert render_daily_briefing(plan_id, at=at, fmt=fmt)


def test_generate_daily_briefing_is_reproducible_for_a_persisted_plan() -> None:
    """A seventh fresh chain: two briefings of the same plan at the same
    instant are identical, including the derived `briefing_id` -- the
    reproducibility claim, checked against real data."""
    at = datetime.now(UTC)
    build_real_governance_chain(at=at)
    plan_id = generate_daily_plan(
        plan_date=at.date(), at=at
    ).daily_plan_version.daily_plan_version_id

    first = generate_daily_briefing(plan_id, at=at)
    second = generate_daily_briefing(plan_id, at=at)

    assert first == second
    assert first.audit.briefing_id == second.audit.briefing_id
