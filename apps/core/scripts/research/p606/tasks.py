"""P606: discovery and code-inspection tasks with computable ground truth.

P605 left one thing unmeasured and it is the thing that decides routing:
**can a delegated worker produce a summary accurate enough to reason
from?** Token impact is already estimated; correctness is not.

**The measurement problem, and why it is solvable here.** Grading a
summary normally needs a human, which makes a pilot expensive and its
result arguable. But the pilot's scope -- discovery and code inspection --
has a property the other categories lack: **the correct answer is
computable from the repository.** "Which modules import X", "what is the
signature of Y", "which tests cover Z" all have answers a script can
derive by parsing the tree. So a worker's output can be graded
mechanically, with no human in the loop and no room for argument about
what counted as right.

This script is that instrument. It generates tasks, and for each one it
computes the answer by parsing the source, so the worker's reply can be
scored as a set comparison.

**Set comparison is the right frame**, and it separates the two failure
modes the brief asks about:

* **omission** = a ground-truth item the worker did not report. Recoverable:
  the frontier model notices something missing and reads the file itself.
  It costs tokens.
* **hallucination** = an item the worker reported that does not exist.
  **Not** recoverable: the frontier model has no way to know, and acts on a
  false premise. It costs wrong work.

Those are not symmetric, and the go/no-go thresholds in the design
document are not symmetric either.

**What this script does NOT do.** It does not run the pilot. It builds and
validates the task set and the grader. Running the pilot needs a worker,
and whether a worker's cost is even measurable here is UNKNOWN -- P602
established that no sub-agent has ever run in this repository's sessions.
"""

from __future__ import annotations

import ast
import json
import random
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple

from aurum_core.routing import TaskSpec, WorkerReport, grade, parse_report

ROOT = Path(__file__).resolve().parents[5]
SRC = ROOT / "apps" / "core" / "src" / "aurum_core"
TESTS = ROOT / "apps" / "core" / "tests"
OUT = ROOT / "docs" / "evidence" / "p606"

SEED = 20260923
"""Fixed so the task set is reproducible. Chosen before any task was run."""

TASKS_PER_KIND = 5


class Task(NamedTuple):
    """One pilot task and the answer computed from the tree."""

    task_id: str
    kind: str
    question: str
    answer: tuple[str, ...]
    answer_size: int
    scope_hint: str


def python_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.py") if "__pycache__" not in p.parts)


def parse(path: Path) -> ast.Module | None:
    try:
        return ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
    except SyntaxError:
        return None


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


# --------------------------------------------------------------- generators


def importers_of(files: list[Path]) -> dict[str, set[str]]:
    """module -> the files that import it. Ground truth for discovery."""
    graph: dict[str, set[str]] = defaultdict(set)
    for path in files:
        tree = parse(path)
        if tree is None:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                parts = node.module.split(".")
                if parts[0] == "aurum_core" and len(parts) > 1:
                    graph[parts[1]].add(rel(path))
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    parts = alias.name.split(".")
                    if parts[0] == "aurum_core" and len(parts) > 1:
                        graph[parts[1]].add(rel(path))
    return graph


def definitions(files: list[Path]) -> dict[str, set[str]]:
    """public symbol -> the files defining it."""
    where: dict[str, set[str]] = defaultdict(set)
    for path in files:
        tree = parse(path)
        if tree is None:
            continue
        for node in tree.body:
            if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
            ) and not node.name.startswith("_"):
                where[node.name].add(rel(path))
    return where


def raisers_of(files: list[Path], exception: str) -> set[str]:
    """Files that raise a given exception. A realistic inspection question."""
    found: set[str] = set()
    for path in files:
        tree = parse(path)
        if tree is None:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Raise) or node.exc is None:
                continue
            target = node.exc
            if isinstance(target, ast.Call):
                target = target.func
            name = getattr(target, "id", None) or getattr(target, "attr", None)
            if name == exception:
                found.add(rel(path))
    return found


def build(rng: random.Random) -> list[Task]:
    src_files = python_files(SRC)
    test_files = python_files(TESTS)
    tasks: list[Task] = []

    # 1. DISCOVERY - which files import a given module?
    graph = importers_of(src_files + test_files)
    usable = sorted(m for m, users in graph.items() if 3 <= len(users) <= 25)
    for module in rng.sample(usable, min(TASKS_PER_KIND, len(usable))):
        answer = tuple(sorted(graph[module]))
        tasks.append(
            Task(
                task_id=f"D-import-{module}",
                kind="discovery",
                question=(
                    f"List every tracked Python file that imports anything from "
                    f"`aurum_core.{module}`. Report repository-relative paths."
                ),
                answer=answer,
                answer_size=len(answer),
                scope_hint="apps/core/src and apps/core/tests",
            )
        )

    # 2. DISCOVERY - where is a public symbol defined?
    defs = definitions(src_files)
    single = sorted(n for n, where in defs.items() if len(where) == 1 and len(n) > 6)
    for name in rng.sample(single, min(TASKS_PER_KIND, len(single))):
        answer = tuple(sorted(defs[name]))
        tasks.append(
            Task(
                task_id=f"D-define-{name}",
                kind="discovery",
                question=(
                    f"Which file defines the public top-level symbol `{name}`? "
                    "Report the repository-relative path."
                ),
                answer=answer,
                answer_size=len(answer),
                scope_hint="apps/core/src/aurum_core",
            )
        )

    # 3. CODE INSPECTION - which files raise a given exception?
    exceptions = sorted(
        {
            node.name
            for path in src_files
            if (tree := parse(path)) is not None
            for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name.endswith("Error")
        }
    )
    for exception in exceptions:
        found = raisers_of(src_files, exception)
        if 2 <= len(found) <= 20:
            answer = tuple(sorted(found))
            tasks.append(
                Task(
                    task_id=f"I-raise-{exception}",
                    kind="code_inspection",
                    question=(
                        f"List every file under `apps/core/src/aurum_core` that "
                        f"raises `{exception}`. Report repository-relative paths."
                    ),
                    answer=answer,
                    answer_size=len(answer),
                    scope_hint="apps/core/src/aurum_core",
                )
            )
        if len([t for t in tasks if t.kind == "code_inspection"]) >= TASKS_PER_KIND:
            break

    return tasks


# ------------------------------------------------------------------ grading
#
# The grader lives in `aurum_core.routing`, not here. P607 built it as the
# pilot's single implementation, and a second copy in this script would be
# a grader that can silently drift from the one the benchmark runs -- so
# the self-test below would then be validating the wrong thing.


def _report(task: Task, reported: list[str], confidence: float = 0.9) -> WorkerReport:
    """A worker report claiming `reported`, for exercising the grader."""
    return parse_report(
        task.task_id,
        json.dumps(
            {
                "findings": reported,
                "evidence": [f"{path}:1 -- claim" for path in reported],
                "confidence": confidence,
            }
        ),
    )


def _spec(task: Task) -> TaskSpec:
    return TaskSpec(
        task_id=task.task_id,
        kind=task.kind,
        question=task.question,
        answer=task.answer,
        scope_hint=task.scope_hint,
    )


def self_test(tasks: list[Task]) -> bool:
    """The grader must score a perfect answer perfectly and a bad one badly.

    An ungraded grader is the obvious way this pilot could produce a
    confident wrong answer, so it is checked before any task ships. It
    exercises `aurum_core.routing.grade` -- the one the benchmark uses.
    """
    ok = True
    for task in tasks[:3]:
        spec = _spec(task)

        perfect = grade(spec, _report(task, list(task.answer)))
        if not (perfect.exact and perfect.recall == 1.0 and perfect.precision == 1.0):
            print(f"  FAIL: perfect answer not scored perfect on {task.task_id}")
            ok = False

        empty = grade(spec, _report(task, []))
        if len(empty.omissions) != task.answer_size or empty.hallucinations:
            print(f"  FAIL: empty answer mis-scored on {task.task_id}")
            ok = False

        invented = grade(spec, _report(task, ["does/not/exist.py"]))
        if len(invented.hallucinations) != 1 or invented.correct:
            print(f"  FAIL: invented answer mis-scored on {task.task_id}")
            ok = False

        half = list(task.answer)[: max(1, task.answer_size // 2)]
        partial = grade(spec, _report(task, half))
        if partial.hallucinations or len(partial.omissions) != (
            task.answer_size - len(half)
        ):
            print(f"  FAIL: partial answer mis-scored on {task.task_id}")
            ok = False
    return ok


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    tasks = build(rng)

    print("=" * 76)
    print("PILOT TASK SET - GROUND TRUTH COMPUTED FROM THE TREE")
    print("=" * 76)
    print(f"{'task':<34}{'kind':<17}{'answers':>9}")
    for task in tasks:
        print(f"{task.task_id[:33]:<34}{task.kind:<17}{task.answer_size:>9}")
    print()
    sizes = [t.answer_size for t in tasks]
    print(f"  tasks                            {len(tasks):>10}")
    print(f"  ground-truth items total         {sum(sizes):>10}")
    print(f"  smallest / largest answer        {min(sizes):>4} / {max(sizes)}")

    print()
    print("=" * 76)
    print("GRADER SELF-TEST")
    print("=" * 76)
    passed = self_test(tasks)
    print(
        f"  perfect / empty / invented / partial answers score correctly: "
        f"{'PASS' if passed else 'FAIL'}"
    )
    if not passed:
        raise SystemExit(1)

    # A worked example, so the scoring is legible rather than asserted.
    print()
    print("=" * 76)
    print("WORKED EXAMPLE - WHAT A DEGRADED ANSWER SCORES")
    print("=" * 76)
    sample = max(tasks, key=lambda t: t.answer_size)
    print(f"  task: {sample.task_id}  ({sample.answer_size} correct answers)")
    keep = list(sample.answer)[: sample.answer_size - 2]
    degraded = grade(
        _spec(sample),
        _report(sample, [*keep, "apps/core/src/aurum_core/imaginary.py"]),
    )
    print("  worker drops 2 real answers and invents 1:")
    print(
        f"    recall        {degraded.recall:>6.1%}   "
        f"({len(degraded.omissions)} omitted)"
    )
    print(
        f"    precision     {degraded.precision:>6.1%}   "
        f"({len(degraded.hallucinations)} hallucinated)"
    )
    print(f"    exact match   {degraded.exact!s:>6}")

    result = {
        "purpose": (
            "task set and grader for the P606 routing pilot; measures "
            "correctness, not tokens"
        ),
        "caveats": {
            "scope": (
                "discovery and code inspection only - the categories whose "
                "answers are computable from the tree"
            ),
            "ground_truth": (
                "derived by parsing the repository at HEAD; it moves when the "
                "tree moves, so the task set is regenerated per pilot run"
            ),
            "not_run": (
                "this builds the instrument; it does not run the pilot, which "
                "needs a worker"
            ),
        },
        "seed": SEED,
        "tasks": [
            {
                "task_id": t.task_id,
                "kind": t.kind,
                "question": t.question,
                "answer": list(t.answer),
                "answer_size": t.answer_size,
                "scope_hint": t.scope_hint,
            }
            for t in tasks
        ],
        "summary": {
            "task_count": len(tasks),
            "ground_truth_items": sum(sizes),
            "min_answer_size": min(sizes),
            "max_answer_size": max(sizes),
            "grader_self_test": "PASS" if passed else "FAIL",
        },
    }
    path = OUT / "tasks.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
