"""Historical audit support (`docs/70` §9, ADR-0054). `OperatorTimeline`
reconstructs "what Aurum knew / what Aurum recommended / what Aurum
approved / what warnings existed" for any historical date -- by calling
the identical `build_operator_snapshot(as_of=...)` a live session uses,
just with a past `as_of`.

**Disclosed simplification (ADR-0054 Context)**: every immutable,
fixed-at-creation fact (`outcome`, `reasoning`, `overall_*_score`,
`created_at`) on a reconstructed snapshot is genuinely historically
exact, since none of the five consumed modules ever mutate those columns
after insert. `status` fields that CAN change after creation
(supersession, publication, archival, expiry) reflect each entity's own
*current* lifecycle position as resolved by its own sibling module, not
a full historical event-log replay bounded to `as_of` -- `operator
_intelligence` owns no persistence of its own and reads only through
each sibling's already-public interface, which does not expose a
"resolve status as of a past timestamp" primitive. This is the same
"disclosed, not fabricated" simplification discipline `validation_science
.overfitting`'s own Probability of Backtest Overfitting/Deflated Sharpe
Ratio functions already established for a different, analogous
platform-arithmetic gap.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from aurum_core.common.time import require_utc
from aurum_core.operator.operator_intelligence.facts import OperatorEvidenceInput
from aurum_core.operator.operator_intelligence.snapshot import (
    OperatorSnapshot,
    build_operator_snapshot,
)

_MAX_TIMELINE_SNAPSHOTS = 400
"""A fixed, disclosed cap -- comfortably covers a year of daily
snapshots (366) -- protecting against an accidentally enormous request
rather than silently truncating one."""


@dataclass(frozen=True, slots=True, kw_only=True)
class OperatorTimeline:
    start: datetime
    end: datetime
    step: timedelta
    snapshots: tuple[OperatorSnapshot, ...]


def reconstruct_operator_snapshot_for_date(
    *, as_of: datetime, evidence: OperatorEvidenceInput | None = None
) -> OperatorSnapshot:
    """`docs/70` §9: the single-date historical reconstruction entry
    point -- a thin, explicitly-named alias of `build_operator_snapshot`
    for historical-audit call sites."""
    require_utc(as_of, field_name="as_of")
    return build_operator_snapshot(as_of=as_of, evidence=evidence)


def reconstruct_operator_timeline(
    *,
    start: datetime,
    end: datetime,
    step: timedelta,
    evidence: OperatorEvidenceInput | None = None,
) -> OperatorTimeline:
    """`docs/70` §9: the ranged historical reconstruction entry point --
    one `OperatorSnapshot` per `step` from `start` to `end` inclusive.
    Raises `ValueError` for a non-positive `step`, `end < start`, or a
    request that would exceed `_MAX_TIMELINE_SNAPSHOTS`."""
    require_utc(start, field_name="start")
    require_utc(end, field_name="end")
    if end < start:
        raise ValueError("end must be >= start")
    if step <= timedelta(0):
        raise ValueError("step must be positive")

    span_steps = (end - start) // step
    if span_steps + 1 > _MAX_TIMELINE_SNAPSHOTS:
        raise ValueError(
            f"requested timeline would produce more than "
            f"{_MAX_TIMELINE_SNAPSHOTS} snapshots -- narrow the range or "
            f"widen the step"
        )

    snapshots: list[OperatorSnapshot] = []
    current = start
    while current <= end:
        snapshots.append(build_operator_snapshot(as_of=current, evidence=evidence))
        current += step

    return OperatorTimeline(start=start, end=end, step=step, snapshots=tuple(snapshots))
