"""Component register: what Aurum already has, and what is genuinely duplicated.

Three measurements, stdlib only.  Run from the repository root:

  1. Which of the calibration metrics the M96 brief requires already exist.
  2. Public-symbol overlap across suspected duplicate module pairs.
  3. How many modules define the same infrastructure symbols instead of
     importing them from `common/`.

Symbol overlap is name-based: two modules can implement the same concept with
different names and this will not see it.  It is evidence of copy-paste
duplication, not of conceptual duplication.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path("apps/core/src/aurum_core")

REQUIRED_METRICS = {
    "Reliability diagrams": r"probability_bucket|reliability",
    "PIT": r"\bpit\b|probability_integral",
    "CRPS": r"crps|continuous_ranked",
    "Brier Score": r"brier",
    "Log Loss": r"log_loss|logloss",
    "Calibration Error": r"calibration_error",
    "Forecast Drift": r"probability_drift|confidence_drift|forecast_drift",
}

SUSPECT_PAIRS = [
    ("hypothesis_engine", "hypothesis_generation"),
    ("knowledge_graph", "knowledge_graph_engine"),
    ("portfolio", "portfolio_intelligence"),
    ("edge", "edge_intelligence"),
    ("decision_engine", "decision_graph"),
    ("validation_evidence_engine", "validation_intelligence"),
    ("discovery", "relationship_discovery"),
    ("paper", "shadow"),
    ("monte_carlo_scenario_engine", "probability"),
    ("causal_reasoning", "symbolic_reasoning"),
]

SHARED_SYMBOLS = [
    "class Base",
    "def get_engine",
    "def session_scope",
    "class LifecycleError",
    "def assert_legal_transition",
]


def _public_symbols(module: str) -> set[str]:
    names: set[str] = set()
    for f in (ROOT / module).rglob("*.py"):
        text = f.open(encoding="utf-8", errors="ignore").read()
        names.update(
            n for n in re.findall(r"^(?:class|def)\s+([A-Za-z_]\w*)", text, re.M)
            if not n.startswith("_")
        )
    return names


def main() -> None:
    source = "\n".join(
        f.open(encoding="utf-8", errors="ignore").read() for f in ROOT.rglob("*.py")
    )

    print("1. CALIBRATION METRICS THE BRIEF REQUIRES")
    have = 0
    for name, pattern in REQUIRED_METRICS.items():
        present = bool(re.search(pattern, source, re.I))
        have += present
        print(f"   {'YES' if present else ' NO':>3}  {name}")
    print(f"   -> {have}/{len(REQUIRED_METRICS)} already implemented\n")

    print("2. PUBLIC-SYMBOL OVERLAP, SUSPECTED DUPLICATE PAIRS")
    for a, b in SUSPECT_PAIRS:
        sa, sb = _public_symbols(a), _public_symbols(b)
        shared = sorted(sa & sb)
        note = ", ".join(shared[:4]) if shared else "nothing"
        print(f"   {a} / {b}: {len(sa)} vs {len(sb)} symbols, {len(shared)} shared ({note})")

    print("\n3. INFRASTRUCTURE SYMBOLS DEFINED PER MODULE INSTEAD OF SHARED")
    modules = [d for d in ROOT.iterdir() if d.is_dir() and not d.name.startswith("__")]
    for symbol in SHARED_SYMBOLS:
        count = sum(
            any(symbol in f.open(encoding="utf-8", errors="ignore").read() for f in d.rglob("*.py"))
            for d in modules
        )
        print(f"   {symbol:<32} defined in {count} modules")


if __name__ == "__main__":
    main()
