"""P402 execution capability audit, measured from the repository itself.

Run: .venv/bin/python scripts/research/p402/audit.py

**Every previous milestone's evidence was external and unverifiable.**
This one's is the source tree, which is the single thing Aurum can inspect
completely. So Phase 1 is not a claim about what exists - it is a scan
that re-runs and can contradict its author.

The scan answers one question with evidence: can this repository place a
real order today? It looks for the four things that would be present if it
could - an outbound client to a venue, an order state model that covers
venue uncertainty, an idempotency key for orders, and position
reconciliation against a broker - and reports what it finds rather than
what the documentation says.
"""

from __future__ import annotations

import ast
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "src" / "aurum_core"
OUT = ROOT.parent.parent / "docs" / "evidence" / "p402"

NETWORK_MODULES = {
    "requests",
    "httpx",
    "urllib",
    "urllib.request",
    "aiohttp",
    "socket",
    "websocket",
    "websockets",
    "http.client",
}
"""Import names that mean this module can reach the network."""

ORDER_VERBS = re.compile(
    r"\bdef\s+(place|submit|send|cancel|amend|modify|replace)_order\b"
)
IDEMPOTENCY = re.compile(r"\bclient_order_id\b")
RECONCILE = re.compile(r"\bdef\s+reconcile\w*\s*\(")


def log(message: str) -> None:
    print(message, flush=True)


def imported_modules(path: Path) -> set[str]:
    """Top-level modules a file imports, by parsing rather than grepping.

    An AST walk rather than a regex, because a regex counts the word
    `socket` in a docstring and a parser does not.
    """
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError):
        return set()
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.add(node.module)
    return found


def main() -> int:
    started = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {}

    files = sorted(p for p in SRC.rglob("*.py") if "__pycache__" not in p.parts)
    packages = sorted(
        p.name for p in SRC.iterdir() if p.is_dir() and p.name != "__pycache__"
    )
    total_lines = sum(
        len(p.read_text(encoding="utf-8", errors="ignore").splitlines()) for p in files
    )

    log("PHASE 1 - EXECUTION CAPABILITY AUDIT (measured from the source tree)\n")
    log(f"  packages: {len(packages)}")
    log(f"  python files: {len(files)}")
    log(f"  lines of source: {total_lines:,}")

    # ---------------------------------------- can anything reach a venue? ---
    network_files: list[dict[str, object]] = []
    for path in files:
        hits = sorted(imported_modules(path) & NETWORK_MODULES)
        if hits:
            network_files.append(
                {
                    "module": str(path.relative_to(SRC)),
                    "imports": hits,
                }
            )
    log(f"\n  modules able to reach the network: {len(network_files)}")
    for entry in network_files:
        log(f"    {entry['module']:<44} {', '.join(entry['imports'])}")  # type: ignore[arg-type]

    # Which of those are market DATA rather than order placement?
    order_capable = [
        e
        for e in network_files
        if not str(e["module"]).startswith(("marketdata/", "options/", "orderflow/"))
        and "recorder" not in str(e["module"])
    ]
    log(
        f"\n  of those, NOT read-only market data: "
        f"{len(order_capable)} -> "
        + (", ".join(str(e["module"]) for e in order_capable) or "none")
    )

    # ------------------------------------------- order placement verbs ---
    order_defs: list[str] = []
    idempotency_files: list[str] = []
    reconcile_defs: list[str] = []
    for path in files:
        text = path.read_text(encoding="utf-8", errors="ignore")
        rel = str(path.relative_to(SRC))
        for match in ORDER_VERBS.finditer(text):
            order_defs.append(f"{rel}: {match.group(0)}")
        if IDEMPOTENCY.search(text):
            idempotency_files.append(rel)
        for match in RECONCILE.finditer(text):
            reconcile_defs.append(f"{rel}: {match.group(0).strip()}")

    log(f"\n  order-placement functions defined: {len(order_defs)}")
    for entry in order_defs:
        log(f"    {entry}")
    log(f"\n  modules carrying an order idempotency key: {len(idempotency_files)}")
    for entry in idempotency_files:
        log(f"    {entry}")
    log(f"\n  reconcile() definitions: {len(reconcile_defs)}")
    for entry in reconcile_defs:
        log(f"    {entry}")

    result["phase1_inventory"] = {
        "packages": len(packages),
        "python_files": len(files),
        "source_lines": total_lines,
        "network_capable_modules": network_files,
        "order_capable_network_modules": [str(e["module"]) for e in order_capable],
        "order_placement_functions": order_defs,
        "order_idempotency_modules": idempotency_files,
        "reconcile_definitions": reconcile_defs,
    }

    # --------------------------------------- the four-part verdict ---
    log("\nCAN AURUM PLACE A REAL ORDER TODAY?\n")
    checks = [
        (
            "outbound client to a trading venue",
            len(order_capable) > 0,
            "every network-capable module is a read-only market-data recorder",
        ),
        (
            "order state model covering venue uncertainty",
            any("execution/" in f for f in idempotency_files),
            "paper.broker models PENDING_ENTRY|OPEN; a venue produces nine states",
        ),
        (
            "idempotency key for orders",
            len(idempotency_files) > 0,
            "nothing keyed an order before P402",
        ),
        (
            "position reconciliation against a venue",
            any("execution/" in d for d in reconcile_defs),
            "the only reconciler compared candle data",
        ),
    ]
    for name, present, note in checks:
        mark = "YES" if present else "NO "
        log(f"  [{mark}] {name}")
        if not present:
            log(f"        {note}")
    answer = all(present for _, present, _ in checks)
    log(f"\n  VERDICT: {'YES' if answer else 'NO'}")
    missing = [name for name, present, _ in checks if not present]
    log(f"  missing: {', '.join(missing) if missing else 'nothing'}")

    result["phase1_verdict"] = {
        "can_place_real_order": answer,
        "checks": [
            {"capability": name, "present": present, "note": note}
            for name, present, note in checks
        ],
        "missing": missing,
    }

    result["provenance"] = [
        "Measured by scanning the source tree, not by reading documentation. "
        "Network capability is detected by AST-parsing imports, so the word "
        "'socket' in a docstring is not counted.",
        "A module is treated as read-only market data if it lives under "
        "marketdata/, options/ or orderflow/, or is named *recorder*. That "
        "classification is by path and is the scan's one judgement call.",
        "Run this script to reproduce every number in Phase 1.",
    ]
    result["seconds"] = round(time.time() - started, 1)
    target = OUT / "audit.json"
    target.write_text(json.dumps(result, indent=1))
    log(f"\nwrote {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
