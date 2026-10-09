"""Loading a benchmark, running both arms, and deciding go / no-go.

The decision function is in the package rather than the runner script
because a threshold that lives in a script is a threshold that gets
adjusted after seeing the result. P606 set these before any data existed
and they are transcribed here unchanged.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from aurum_core.routing.dispatch import DispatchResult
from aurum_core.routing.models import RoutingError, RunMetrics, TaskKind, TaskSpec

Decision = Literal["GO", "CONDITIONAL_GO", "NO_GO"]

MIN_RECALL_TOKEN_BREAKEVEN = 0.381
"""P606, measured: below this, routing costs more than it saves even when
every omission is caught. The most pessimistic scenario in P605's sweep."""

MIN_RECALL_CONDITIONAL = 0.60
"""P606's conditional-go bar, above the token break-even."""

MIN_DISCRIMINATION = 0.0
"""P606's calibration criterion, stated as a number.

"High confidence no more accurate than low" means a discrimination at or
below zero. Set at zero rather than something comfortable because the
criterion is directional: any positive signal is usable, none is not.
Calibration ERROR is reported alongside as a diagnostic, but is not a
gate -- a uniformly overconfident worker that still ranks correctly is
usable, and P606 did not ask for more than that."""

WIDEN_AT_ITEMS = 200
"""P606: 66 items bound the hallucination rate only at 3/66 = 4.5%. A
clean run justifies widening to ~200 items (1.5%), not deploying."""


@dataclass(frozen=True, slots=True)
class Verdict:
    decision: Decision
    reasons: tuple[str, ...]

    @property
    def blocked(self) -> bool:
        return self.decision == "NO_GO"


def load_tasks(path: Path) -> tuple[TaskSpec, ...]:
    """Read P606's generated benchmark.

    The file is produced by `scripts/research/p606/tasks.py`, which derives
    every answer by parsing the tree. Ground truth moves when the tree
    moves, so a stored run records the tasks it used.
    """
    raw: Any = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or "tasks" not in raw:
        raise RoutingError(f"{path}: not a P606 task file")

    tasks: list[TaskSpec] = []
    for entry in raw["tasks"]:
        kind = entry["kind"]
        if kind not in ("discovery", "code_inspection"):
            raise RoutingError(
                f"{entry['task_id']}: kind {kind!r} is outside the pilot's "
                "scope -- P606 restricted routing to discovery and code "
                "inspection"
            )
        narrowed: TaskKind = kind
        tasks.append(
            TaskSpec(
                task_id=entry["task_id"],
                kind=narrowed,
                question=entry["question"],
                answer=tuple(entry["answer"]),
                scope_hint=entry["scope_hint"],
            )
        )
    return tuple(tasks)


def decide(routed: RunMetrics, items_graded: int) -> Verdict:
    """Apply P606's go/no-go criteria. Asymmetric, and set in advance.

    Hallucination is checked first and is disqualifying on its own. The
    asymmetry is not strictness for its own sake: an omission's cost is
    bounded and was computed, a fabrication's is not.
    """
    reasons: list[str] = []

    if routed.tasks_with_hallucination:
        reasons.append(
            f"NO-GO: {routed.tasks_with_hallucination} task(s) produced a "
            f"fabricated path ({routed.total_hallucinations} in total). A "
            "fabrication is not detected downstream, and this benchmark is "
            "too small to bound its rate below ~4.5%"
        )
        return Verdict("NO_GO", tuple(reasons))

    # P606's stated criterion is DISCRIMINATION -- "high confidence no more
    # accurate than low" -- not calibration error. A uniformly overconfident
    # worker that still ranks its own answers correctly is usable; one that
    # cannot rank them is not, whatever its average confidence.
    if routed.discrimination is None:
        reasons.append(
            "NO-GO: every answer carried the same confidence, so whether "
            "stated confidence tracks accuracy is UNDEFINED. A worker that "
            "cannot rank its own answers gives the frontier model nothing "
            "to act on, and every omission is then silent"
        )
        return Verdict("NO_GO", tuple(reasons))

    if routed.discrimination <= MIN_DISCRIMINATION:
        reasons.append(
            f"NO-GO: high-confidence answers are {routed.discrimination:+.1%} "
            "more accurate than low-confidence ones. Stated confidence does "
            "not track accuracy, so every omission is silent and the 38-74% "
            "omission tolerance collapses to zero"
        )
        return Verdict("NO_GO", tuple(reasons))

    if routed.mean_recall < MIN_RECALL_TOKEN_BREAKEVEN:
        reasons.append(
            f"NO-GO: recall {routed.mean_recall:.1%} is below the "
            f"{MIN_RECALL_TOKEN_BREAKEVEN:.1%} token break-even. Routing "
            "costs more than it saves even when every omission is caught"
        )
        return Verdict("NO_GO", tuple(reasons))

    if routed.mean_recall < MIN_RECALL_CONDITIONAL:
        reasons.append(
            f"recall {routed.mean_recall:.1%} clears the token break-even "
            f"but not the {MIN_RECALL_CONDITIONAL:.0%} conditional bar"
        )
        return Verdict("NO_GO", tuple(reasons))

    if items_graded < WIDEN_AT_ITEMS:
        reasons.append(
            f"CONDITIONAL GO: no fabrication, recall {routed.mean_recall:.1%}, "
            f"calibration error {routed.expected_calibration_error:.3f}. But "
            f"{items_graded} items bound the fabrication rate only at "
            f"{3 / max(1, items_graded):.1%} -- widen to {WIDEN_AT_ITEMS}+ "
            "items before deploying"
        )
        return Verdict("CONDITIONAL_GO", tuple(reasons))

    reasons.append(
        f"GO: no fabrication over {items_graded} items, recall "
        f"{routed.mean_recall:.1%}, calibration error "
        f"{routed.expected_calibration_error:.3f}"
    )
    return Verdict("GO", tuple(reasons))


def report_payload(
    tasks: Sequence[TaskSpec],
    results: Sequence[DispatchResult],
    metrics: Sequence[RunMetrics],
    verdict: Verdict,
) -> dict[str, Any]:
    """The run record. Everything needed to re-grade without the tree."""
    return {
        "benchmark": {
            "tasks": len(tasks),
            "ground_truth_items": sum(len(t.answer) for t in tasks),
            "task_ids": [t.task_id for t in tasks],
        },
        "arms": [
            {
                "arm": m.arm,
                "tasks": m.tasks,
                "mean_recall": round(m.mean_recall, 4),
                "mean_precision": round(m.mean_precision, 4),
                "exact_matches": m.exact_matches,
                "tasks_with_hallucination": m.tasks_with_hallucination,
                "total_hallucinations": m.total_hallucinations,
                "total_omissions": m.total_omissions,
                "flagged_omission_share": round(m.flagged_omission_share, 4),
                "escalations": m.escalations,
                "expected_calibration_error": round(m.expected_calibration_error, 4),
                "discrimination": (
                    None if m.discrimination is None else round(m.discrimination, 4)
                ),
                "calibration_bins": [
                    {
                        "range": [b.lower, b.upper],
                        "count": b.count,
                        "mean_confidence": round(b.mean_confidence, 4),
                        "mean_accuracy": round(b.mean_accuracy, 4),
                        "gap": round(b.gap, 4),
                    }
                    for b in m.calibration_bins
                ],
            }
            for m in metrics
        ],
        "failures": [
            {"arm": r.arm, "task_id": tid, "error": err}
            for r in results
            for tid, err in r.failures
        ],
        "verdict": {"decision": verdict.decision, "reasons": list(verdict.reasons)},
    }
