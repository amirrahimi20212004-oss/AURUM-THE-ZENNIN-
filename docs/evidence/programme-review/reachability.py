"""Module-level reachability audit of aurum_core.

Answers one question: how much of the codebase is reachable from an entry point
that has ever produced a result?  Entry points are the research scripts under
apps/core/scripts, main.py/__main__.py, and the API surface.

Stdlib only.  Run from the repository root:  python3 reachability.py

CAVEAT: this is a STATIC import analysis.  Dynamic dispatch, plugin registries
or entry points outside the paths examined would make some module reachable that
is counted here as dead.  The error direction is known -- it lowers the dead
fraction, never raises it.  Re-run with runtime coverage before deleting code.
"""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

ROOT = Path("apps/core/src/aurum_core")
TESTS = Path("apps/core/tests")
SCRIPTS = Path("apps/core/scripts")


def _loc(paths) -> int:
    return sum(
        len(p.open(encoding="utf-8", errors="ignore").readlines()) for p in paths
    )


def _imports(text: str, module: str) -> bool:
    return bool(
        re.search(rf"from aurum_core\.{module}[.\s]|import aurum_core\.{module}\b", text)
    )


def main() -> None:
    modules = [d.name for d in ROOT.iterdir() if d.is_dir() and not d.name.startswith("__")]
    loc = {m: _loc((ROOT / m).rglob("*.py")) for m in modules}

    edges: dict[str, set[str]] = defaultdict(set)
    for m in modules:
        text = "\n".join(
            f.open(encoding="utf-8", errors="ignore").read() for f in (ROOT / m).rglob("*.py")
        )
        edges[m] = {o for o in modules if o != m and _imports(text, o)}

    seeds = [*SCRIPTS.rglob("*.py"), ROOT / "main.py", ROOT / "__main__.py", *(ROOT / "api").rglob("*.py")]
    seed_text = "\n".join(
        f.open(encoding="utf-8", errors="ignore").read() for f in seeds if f.exists()
    )
    reachable = {m for m in modules if _imports(seed_text, m)}

    queue = list(reachable)
    while queue:
        for neighbour in edges[queue.pop()]:
            if neighbour not in reachable:
                reachable.add(neighbour)
                queue.append(neighbour)

    total = sum(loc.values())
    live = sum(loc[m] for m in reachable)
    dead_modules = sorted(((loc[m], m) for m in modules if m not in reachable), reverse=True)

    test_loc = dict.fromkeys(modules, 0)
    test_fns = dict.fromkeys(modules, 0)
    for f in TESTS.rglob("*.py"):
        text = f.open(encoding="utf-8", errors="ignore").read()
        hits = [m for m in modules if re.search(rf"aurum_core\.{m}[.\s]", text)]
        if not hits:
            continue
        lines, fns = len(text.splitlines()), text.count("def test_")
        for m in hits:
            test_loc[m] += lines // len(hits)
            test_fns[m] += fns // len(hits)

    dead_test_loc = sum(test_loc[m] for m in modules if m not in reachable)
    dead_test_fns = sum(test_fns[m] for m in modules if m not in reachable)

    print(f"modules                    {len(reachable):>3}/{len(modules)} reachable")
    print(f"source reachable           {live:>9,}  ({100 * live / total:.1f}%)")
    print(f"source UNREACHABLE         {total - live:>9,}  ({100 * (total - live) / total:.1f}%)")
    print(f"tests guarding dead code   {dead_test_loc:>9,}  ({dead_test_fns:,} test functions)")
    print(f"\ntotal dead weight          {total - live + dead_test_loc:>9,} lines")
    print("\nlargest unreachable modules:")
    for lines, name in dead_modules[:15]:
        print(f"   {name:<32} {lines:>7,}")
    print(f"   ... and {max(0, len(dead_modules) - 15)} more")


if __name__ == "__main__":
    main()
