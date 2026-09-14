"""M97 forecast lifecycle trace: find dead forecasts by counting call sites.

A forecast is dead when it is produced but never reaches resolution, scoring and
calibration.  This script locates the break by asking three mechanical questions:

  1. Which types carry a forecast field, and which require an outcome?
  2. How many SOURCE call sites supply `expected_probability`?
  3. How many SOURCE callers does each lifecycle function have, against tests?

Stdlib only.  Run from the repository root:  python3 forecast_trace.py

Static analysis: a value supplied through dynamic dispatch, kwargs expansion or a
plugin registry would not appear here.  Settle that by ingesting one
production-shaped trade and asserting the Brier score is not None.
"""

from __future__ import annotations

import re
from pathlib import Path

SRC = Path("apps/core/src/aurum_core")
TESTS = Path("apps/core/tests")

LIFECYCLE_FUNCTIONS = [
    "estimate_probability",
    "update_posterior",
    "generate_calibration_report",
    "compute_brier_score",
    "ingest_completed_research_trade",
    "resolve_open_position",
]

FORECAST_CARRIERS = {
    "SetupCandidate": SRC / "strategies/framework/outputs.py",
    "TradeResult": SRC / "research/execution.py",
    "EdgeObservation": SRC / "edge/observations.py",
}


def _dataclass_fields(path: Path, name: str) -> tuple[list[str], list[str]]:
    """Return (required, optional) field names of a dataclass."""
    text = path.open(encoding="utf-8", errors="ignore").read()
    body = re.search(rf"class {name}[^\n]*:\n((?:.|\n)*?)(?=\n@|\nclass |\ndef )", text)
    required: list[str] = []
    optional: list[str] = []
    if not body:
        return required, optional
    for line in body.group(1).split("\n"):
        m = re.match(r"    (\w+):\s*([^=]+?)(\s*=\s*.*)?$", line)
        if m:
            (optional if m.group(3) else required).append(m.group(1))
    return required, optional


def _count(pattern: str, root: Path) -> int:
    return sum(
        len(re.findall(pattern, f.open(encoding="utf-8", errors="ignore").read()))
        for f in root.rglob("*.py")
    )


def main() -> None:
    print("1. WHICH TYPES CARRY A FORECAST?")
    for name, path in FORECAST_CARRIERS.items():
        required, optional = _dataclass_fields(path, name)
        has_prob = [f for f in required + optional if "probab" in f or "confidence" in f]
        print(f"   {name:<18} {len(required):>2} required, {len(optional):>2} optional")
        print(f"   {'':18} outcome required: {'outcome' in required}")
        print(f"   {'':18} forecast fields:  {has_prob or 'NONE'}")

    print("\n2. WHO SUPPLIES expected_probability?")
    src_all = _count(r"expected_probability\s*=", SRC)
    src_edge = _count(r"expected_probability\s*=", SRC / "edge")
    print(f"   source assignments anywhere:        {src_all}")
    print(f"   of those, inside edge/ itself:      {src_edge}")
    print(f"   SUPPLIED BY A CALLER OUTSIDE edge/: {src_all - src_edge}")

    print("\n3. LIFECYCLE CALL SITES (definitions excluded)")
    print(f"   {'function':<34} {'src':>5} {'tests':>6}")
    for fn in LIFECYCLE_FUNCTIONS:
        call = rf"(?<!def )\b{fn}\("
        print(f"   {fn:<34} {_count(call, SRC):>5} {_count(call, TESTS):>6}")

    print("\n4. DEPENDENCY DIRECTION (constrains where a resolver may live)")
    imp = r"(?:from|import) aurum_core\.%s\b"
    e2r = _count(imp % "research", SRC / "edge")
    r2e = _count(imp % "edge", SRC / "research")
    print(f"   edge -> research imports: {e2r}")
    print(f"   research -> edge imports: {r2e}   (docstring mentions are not imports)")
    print("   A resolver callable by both must be a leaf module importing neither.")


if __name__ == "__main__":
    main()
