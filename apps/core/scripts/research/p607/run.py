"""P607: run the P606 routing benchmark end to end.

    python apps/core/scripts/research/p607/run.py [--worker scripted:perfect]

**What this does.** Loads P606's generated benchmark, dispatches every
task to a worker, grades each reply against ground truth computed from the
tree, aggregates recall / hallucination / calibration, applies P606's
go/no-go rule, and writes a run record.

**Which workers exist.** Only scripted ones, and that is deliberate. A
real worker is an LLM behind the `Worker` Protocol; P602 established that
no sub-agent has ever run in this repository's sessions, so whether one's
cost is even recordable here is UNKNOWN. The scripted workers exercise
every path the harness must handle -- correct, omitting, fabricating,
malformed, escalating -- so the harness is trustworthy before a real
worker is plugged into it.

    --worker scripted:perfect      every answer correct        -> GO-shaped
    --worker scripted:omitting     drops answers, flags gaps   -> recall drop
    --worker scripted:silent       drops answers, flags none   -> miscalibrated
    --worker scripted:calibrated   incomplete but ranked       -> CONDITIONAL GO
    --worker scripted:miscalibrated same errors, ranking inverted -> NO-GO
    --worker scripted:fabricating  invents one path per task   -> NO-GO

**Running with a real worker** is one substitution: implement `answer()`
against whatever spawns the worker, and pass it to `dispatch`. Nothing
else in the harness changes, which is the point of the Protocol.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
"""Repository root. parents[5] because this file sits five directories
deep: p607 / research / scripts / core / apps / <root>."""

sys.path.insert(0, str(ROOT / "apps" / "core" / "src"))

from aurum_core.routing import (  # noqa: E402
    ScriptedWorker,
    calibrated_reply,
    decide,
    dispatch,
    fabricating_reply,
    load_tasks,
    miscalibrated_reply,
    omitting_reply,
    perfect_reply,
    report_payload,
    summarise,
)

TASKS = ROOT / "docs" / "evidence" / "p606" / "tasks.json"
OUT = ROOT / "docs" / "evidence" / "p607"


def build_worker(kind: str, tasks: tuple[object, ...]) -> ScriptedWorker:
    """Script a worker of the requested shape across every task."""
    replies: dict[str, str] = {}
    for index, task in enumerate(tasks):
        assert hasattr(task, "task_id")
        if kind == "perfect":
            replies[task.task_id] = perfect_reply(task)  # type: ignore[arg-type]
        elif kind == "omitting":
            replies[task.task_id] = omitting_reply(task, drop=1, flag=True)  # type: ignore[arg-type]
        elif kind == "silent":
            replies[task.task_id] = omitting_reply(task, drop=1, flag=False)  # type: ignore[arg-type]
        elif kind == "calibrated":
            replies[task.task_id] = calibrated_reply(task, index)  # type: ignore[arg-type]
        elif kind == "miscalibrated":
            replies[task.task_id] = miscalibrated_reply(task, index)  # type: ignore[arg-type]
        elif kind == "fabricating":
            replies[task.task_id] = fabricating_reply(task, invent=1)  # type: ignore[arg-type]
        else:
            raise SystemExit(f"unknown scripted worker {kind!r}")
    return ScriptedWorker(replies=replies)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", default="scripted:perfect")
    parser.add_argument("--tasks", type=Path, default=TASKS)
    parser.add_argument("--out", type=Path, default=OUT / "run.json")
    args = parser.parse_args()

    if not args.tasks.exists():
        print(f"benchmark not found at {args.tasks}")
        print("generate it first: python apps/core/scripts/research/p606/tasks.py")
        return 1

    tasks = load_tasks(args.tasks)
    provider, _, kind = args.worker.partition(":")
    if provider != "scripted":
        print(f"only scripted workers exist in this package; got {provider!r}.")
        print("A real worker implements the Worker Protocol -- see the module")
        print("docstring. It is not implemented here on purpose.")
        return 1

    worker = build_worker(kind or "perfect", tasks)

    print("=" * 74)
    print(f"P606 ROUTING BENCHMARK -- worker: {args.worker}")
    print("=" * 74)
    print(f"  tasks                            {len(tasks):>10}")
    print(
        f"  ground-truth items               "
        f"{sum(len(t.answer) for t in tasks):>10}"
    )
    print()

    result = dispatch(tasks, worker, arm="routed")
    metrics = summarise(result.grades, result.reports, arm="routed")

    print(f"{'task':<34}{'recall':>9}{'precision':>11}{'conf':>7}{'':>3}")
    for graded in result.grades:
        flag = " !" if graded.hallucinated else ""
        print(
            f"{graded.task_id[:33]:<34}{graded.recall:>9.1%}"
            f"{graded.precision:>11.1%}{graded.confidence:>7.2f}{flag}"
        )
    for task_id, error in result.failures:
        print(f"{task_id[:33]:<34}{'PARSE FAILED':>27}")
        print(f"    {error}")

    print()
    print("=" * 74)
    print("METRICS")
    print("=" * 74)
    print(f"  mean recall                      {metrics.mean_recall:>10.1%}")
    print(f"  mean precision                   {metrics.mean_precision:>10.1%}")
    print(
        f"  exact matches                    {metrics.exact_matches:>10} "
        f"of {metrics.tasks}"
    )
    print(
        f"  tasks with a fabricated path     " f"{metrics.tasks_with_hallucination:>10}"
    )
    print(f"  fabricated paths in total        " f"{metrics.total_hallucinations:>10}")
    print(f"  omissions in total               {metrics.total_omissions:>10}")
    print(
        f"  ...of which flagged as unresolved"
        f"{metrics.flagged_omission_share:>10.1%}"
    )
    print(f"  escalations                      {metrics.escalations:>10}")
    print(
        f"  expected calibration error       "
        f"{metrics.expected_calibration_error:>10.3f}"
    )
    if metrics.discrimination is None:
        print(
            f"  discrimination                   {'UNDEFINED':>10}  "
            "(one confidence band)"
        )
    else:
        print(
            f"  discrimination                   "
            f"{metrics.discrimination:>+10.1%}  (high minus low accuracy)"
        )
    if metrics.calibration_bins:
        print()
        print(f"{'confidence band':<20}{'n':>5}{'stated':>10}{'actual':>10}{'gap':>9}")
        for band in metrics.calibration_bins:
            label = f"{band.lower:.1f} - {band.upper:.1f}"
            print(
                f"{label:<20}{band.count:>5}{band.mean_confidence:>10.2f}"
                f"{band.mean_accuracy:>10.2f}{band.gap:>+9.2f}"
            )

    items = sum(len(t.answer) for t in tasks)
    verdict = decide(metrics, items_graded=items)
    print()
    print("=" * 74)
    print(f"VERDICT: {verdict.decision}")
    print("=" * 74)
    for reason in verdict.reasons:
        print(f"  {reason}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    payload = report_payload(tasks, [result], [metrics], verdict)
    payload["worker"] = args.worker
    args.out.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
