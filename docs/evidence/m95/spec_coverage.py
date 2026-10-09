"""Map the M95 stochastic-integration specification onto code that already exists.

Answers: how much of what the M95 brief asks us to design is already written, and
how much of that is reachable from an entry point that ever produced a result?

Stdlib only.  Run from the repository root:  python3 spec_coverage.py

CAVEAT: static import analysis.  Dynamic dispatch or entry points outside the
examined paths would make some counted-dead module reachable.  The error
direction lowers the dead fraction; it never raises it.
"""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

ROOT = Path("apps/core/src/aurum_core")
TESTS = Path("apps/core/tests")
SCRIPTS = Path("apps/core/scripts")

# Which existing modules implement which phase of the M95 brief.
SPEC: dict[str, list[str]] = {
    "Phase 3 · Probabilistic Decision Engine": ["decision_engine", "decision_graph"],
    "Phase 4 · Monte Carlo Integration": ["monte_carlo_scenario_engine", "probability"],
    "Phase 6 · Participant Intelligence": ["behavioural_finance", "participants"],
    "Phase 7 · Execution Intelligence": ["execution_analysis", "orderflow"],
    "Phase 8 · Portfolio Intelligence": ["portfolio", "portfolio_intelligence"],
    "Edge + validation machinery": ["edge", "edge_intelligence", "paper", "shadow", "challenger"],
}


def _imports(text: str, module: str) -> bool:
    return bool(
        re.search(rf"from aurum_core\.{module}[.\s]|import aurum_core\.{module}\b", text)
    )


def _reachable(modules: list[str]) -> set[str]:
    edges: dict[str, set[str]] = defaultdict(set)
    for module in modules:
        text = "\n".join(
            f.open(encoding="utf-8", errors="ignore").read()
            for f in (ROOT / module).rglob("*.py")
        )
        edges[module] = {o for o in modules if o != module and _imports(text, o)}

    seeds = [
        *SCRIPTS.rglob("*.py"),
        ROOT / "main.py",
        ROOT / "__main__.py",
        *(ROOT / "api").rglob("*.py"),
    ]
    seed_text = "\n".join(
        f.open(encoding="utf-8", errors="ignore").read() for f in seeds if f.exists()
    )

    found = {m for m in modules if _imports(seed_text, m)}
    queue = list(found)
    while queue:
        for neighbour in edges[queue.pop()]:
            if neighbour not in found:
                found.add(neighbour)
                queue.append(neighbour)
    return found


def main() -> None:
    modules = [d.name for d in ROOT.iterdir() if d.is_dir() and not d.name.startswith("__")]
    loc = {
        m: sum(len(f.open(encoding="utf-8", errors="ignore").readlines()) for f in (ROOT / m).rglob("*.py"))
        for m in modules
    }
    reachable = _reachable(modules)

    test_loc = dict.fromkeys(modules, 0)
    test_fns = dict.fromkeys(modules, 0)
    for f in TESTS.rglob("*.py"):
        text = f.open(encoding="utf-8", errors="ignore").read()
        hits = [m for m in modules if re.search(rf"aurum_core\.{m}[.\s]", text)]
        if not hits:
            continue
        for m in hits:
            test_loc[m] += len(text.splitlines()) // len(hits)
            test_fns[m] += text.count("def test_") // len(hits)

    print(f"{'M95 asks us to design...':46} {'LOC':>7} {'tests':>7} {'fns':>6}  status")
    print("-" * 92)
    totals = [0, 0, 0]
    for phase, names in SPEC.items():
        lines = sum(loc.get(m, 0) for m in names)
        tlines = sum(test_loc.get(m, 0) for m in names)
        fns = sum(test_fns.get(m, 0) for m in names)
        dead = [m for m in names if m not in reachable]
        totals = [totals[0] + lines, totals[1] + tlines, totals[2] + fns]
        status = f"{len(dead)}/{len(names)} unreachable" if dead else "reachable"
        print(f"{phase:46} {lines:>7,} {tlines:>7,} {fns:>6,}  {status}")
        print(f"{'    → ' + ', '.join(names):46}")
    print("-" * 92)
    print(f"{'ALREADY WRITTEN':46} {totals[0]:>7,} {totals[1]:>7,} {totals[2]:>6,}")


if __name__ == "__main__":
    main()
