"""The DB-touching entry points (`docs/72` §20, ADR-0056).

This is the **only** file in the subpackage that reads anything. It
gathers the three already-complete planning artefacts a briefing is
built from -- the plan, the comparison against yesterday, and the
plan-level explanation -- and calls straight through to the pure
`build_daily_briefing`. Beyond one `require_utc` input guard ahead of
the first read (`gather_briefing_inputs`), it adds no logic of its own,
which is the point:
everything that decides anything lives one layer down in
`daily_planning`, and everything that formats anything lives in the pure
modules beside this one.

All three reads go through `daily_planning`'s own public functions. This
subpackage never calls a `daily_planning.repository` function, never
opens a session, and owns no schema, table, migration, or role of its
own (`README.md` Context) -- a briefing is a projection of a plan, not a
record in its own right.
"""

from datetime import datetime

from aurum_core.common.time import require_utc
from aurum_core.operator.daily_briefing.briefing import (
    BriefingInputs,
    build_daily_briefing,
)
from aurum_core.operator.daily_briefing.model import DailyBriefing
from aurum_core.operator.daily_briefing.renderers import RENDERER_VERSION, render
from aurum_core.operator.daily_planning.comparison import compare_daily_plans
from aurum_core.operator.daily_planning.explanation import explain_daily_plan
from aurum_core.operator.daily_planning.facts import DailyPlanningEvidenceInput
from aurum_core.operator.daily_planning.snapshot import (
    build_current_daily_plan,
    build_daily_plan,
)
from aurum_core.operator.operator_intelligence.snapshot import OperatorSnapshot


def gather_briefing_inputs(
    daily_plan_version_id: str,
    *,
    at: datetime,
    evidence: DailyPlanningEvidenceInput | None = None,
    operator_snapshot: OperatorSnapshot | None = None,
) -> BriefingInputs:
    """`docs/72` §20. Raises `ValueError` for a naive `at`, and
    `LookupError` (via `build_daily_plan`) if `daily_plan_version_id`
    does not exist.

    The `require_utc` guard is deliberately *ahead* of the first read.
    `build_daily_plan` would reject a naive `at` on its own, but only
    after resolving the plan version, so a caller who passed both a bad
    instant and an unknown id would see `LookupError` and never learn
    about the real bug. A naive datetime is a programming error and
    should not need a database round-trip to surface. This is input
    validation, not logic -- the module docstring's "adds no logic of
    its own" still holds."""
    require_utc(at, field_name="at")
    return BriefingInputs(
        plan=build_daily_plan(daily_plan_version_id, at=at, evidence=evidence),
        comparison=compare_daily_plans(daily_plan_version_id),
        explanation=explain_daily_plan(daily_plan_version_id),
        operator_snapshot=operator_snapshot,
    )


def generate_daily_briefing(
    daily_plan_version_id: str,
    *,
    at: datetime,
    evidence: DailyPlanningEvidenceInput | None = None,
    operator_snapshot: OperatorSnapshot | None = None,
    briefing_id: str | None = None,
) -> DailyBriefing:
    """`docs/72` §20. `at` is both the instant the plan is reconstructed
    against and the briefing's own `generated_at` -- deliberately the
    same value, so the audit trail cannot claim the briefing was built
    from a snapshot taken at a different moment than it actually was
    (`briefing.py` docstring)."""
    inputs = gather_briefing_inputs(
        daily_plan_version_id,
        at=at,
        evidence=evidence,
        operator_snapshot=operator_snapshot,
    )
    return build_daily_briefing(
        inputs,
        generated_at=at,
        renderer_version=RENDERER_VERSION,
        briefing_id=briefing_id,
    )


def generate_current_daily_briefing(
    *,
    at: datetime,
    evidence: DailyPlanningEvidenceInput | None = None,
    operator_snapshot: OperatorSnapshot | None = None,
    briefing_id: str | None = None,
) -> DailyBriefing | None:
    """`docs/72` §20. `None` when no plan has ever been generated --
    mirrors `build_current_daily_plan`'s own contract one layer down,
    never a fabricated empty briefing."""
    plan = build_current_daily_plan(at=at, evidence=evidence)
    if plan is None:
        return None
    return generate_daily_briefing(
        plan.daily_plan_version.daily_plan_version_id,
        at=at,
        evidence=evidence,
        operator_snapshot=operator_snapshot,
        briefing_id=briefing_id,
    )


def render_daily_briefing(
    daily_plan_version_id: str,
    *,
    at: datetime,
    fmt: str,
    evidence: DailyPlanningEvidenceInput | None = None,
    operator_snapshot: OperatorSnapshot | None = None,
    briefing_id: str | None = None,
) -> str:
    """`docs/72` §20. Convenience for the common "read a plan, hand the
    operator one rendered artefact" call. Raises
    `UnknownBriefingFormatError` for an unknown `fmt`."""
    briefing = generate_daily_briefing(
        daily_plan_version_id,
        at=at,
        evidence=evidence,
        operator_snapshot=operator_snapshot,
        briefing_id=briefing_id,
    )
    return render(briefing, fmt=fmt)
