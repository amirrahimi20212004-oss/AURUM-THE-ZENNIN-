"""Fact gathering for `daily_planning` (`docs/71` §4, ADR-0055).

**Reuse, don't duplicate, applied at the widest scope this arc has used
it**: rather than re-deriving Research/Validation/Risk/Portfolio/
Decision facts directly (which would mean a second, parallel
implementation of exactly what `operator_intelligence.gather_operator_facts`
already does), `gather_daily_planning_facts` calls
`operator_intelligence.build_operator_snapshot(as_of=...)` **once** and
reuses its entire `OperatorSnapshot` wholesale -- readiness, plan,
digest, state, and the underlying `OperatorFacts` bundle (allocation
set/allocations/risk review/decision/opportunities/rankings/edges/edge
health/validations) all come along for free. This is the widest
application yet of the "consume already-governed facts, never
re-derive" discipline `operator_intelligence` itself established one
layer down (ADR-0054 Context) -- `daily_planning` sits *above*
`operator_intelligence` in the consumption stack, exactly as the
instruction's own "may consume: Research, Validation Science, Risk,
Portfolio, Decision Authorisation, Operator Intelligence" list implies.

**Genuinely unavailable facts, caller-supplied, never fabricated**
(mirrors `OperatorEvidenceInput`'s own established precedent one layer
down): this platform has no economic-calendar/news-event integration
anywhere (`MacroEvent`), no directional (long/short) field on any
`Opportunity`/`Edge` (`opportunity_directions`), and
`capital_allocation.OpportunityClassification`'s own `asset_class`/
`instrument` fields are per-*allocation-cycle* caller input, not a
persisted platform fact `daily_planning` can read back -- so an
opportunity's own "Asset" label and "Trigger Zone" are also caller-
supplied here, every unset entry defaulting to `"unclassified"`/`None`
respectively, never guessed.
"""

from dataclasses import dataclass, field
from datetime import date, datetime

from aurum_core.common.time import require_utc
from aurum_core.operator.operator_intelligence import (
    OperatorEvidenceInput,
    OperatorSnapshot,
    build_operator_snapshot,
)

KNOWN_MACRO_EVENT_TYPES: frozenset[str] = frozenset(
    {
        "economic_release",
        "central_bank_event",
        "options_expiry",
        "major_earnings",
        "market_holiday",
        "volatility_window",
    }
)

MACRO_EVENT_IMPORTANCE_LEVELS: frozenset[str] = frozenset({"high", "medium", "low"})


@dataclass(frozen=True, slots=True, kw_only=True)
class MacroEvent:
    """`docs/71` §10. Every field is caller-supplied -- this platform
    has no economic-calendar/news-event feed anywhere (module
    docstring)."""

    macro_event_id: str
    event_type: str
    description: str
    scheduled_at: datetime
    importance: str
    relevant_assets: tuple[str, ...]
    expected_impact: str
    historical_context: str | None = None
    supporting_evidence: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanningEvidenceInput:
    """Every fact genuinely unavailable to this module's own upstream
    sources -- always caller-supplied, never fabricated (module
    docstring). Mirrors `OperatorEvidenceInput`'s own "caller-supplied,
    never fetched" precedent, widened to cover macro events and the
    per-opportunity asset/direction/trigger-zone labels no consumed
    module persists."""

    macro_events: tuple[MacroEvent, ...] = ()
    opportunity_assets: dict[str, str] = field(default_factory=dict)
    opportunity_directions: dict[str, str] = field(default_factory=dict)
    trigger_zones: dict[str, str] = field(default_factory=dict)
    market_data_freshness_minutes: int | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanningFacts:
    """The complete, immutable bundle one `DailyPlan` generation is
    built from -- one `OperatorSnapshot` (itself a full `OperatorFacts`
    bundle) plus the caller's own `DailyPlanningEvidenceInput`."""

    as_of: datetime
    plan_date: date
    operator_snapshot: OperatorSnapshot
    evidence: DailyPlanningEvidenceInput


def gather_daily_planning_facts(
    *,
    as_of: datetime,
    plan_date: date,
    evidence: DailyPlanningEvidenceInput | None = None,
) -> DailyPlanningFacts:
    """`docs/71` §4. `as_of` must be timezone-aware; `plan_date` is the
    trading day this plan is *for* (independent of `as_of`, which is
    simply when the plan was generated)."""
    require_utc(as_of, field_name="as_of")
    resolved_evidence = (
        evidence if evidence is not None else DailyPlanningEvidenceInput()
    )
    operator_evidence = OperatorEvidenceInput(
        market_data_freshness_minutes=resolved_evidence.market_data_freshness_minutes
    )
    snapshot = build_operator_snapshot(as_of=as_of, evidence=operator_evidence)
    return DailyPlanningFacts(
        as_of=as_of,
        plan_date=plan_date,
        operator_snapshot=snapshot,
        evidence=resolved_evidence,
    )
