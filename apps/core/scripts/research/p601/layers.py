"""P601 part 3: map the existing corpus onto L1-L6 and budget the result.

The brief asks which existing files become findings, questions, campaigns,
decisions and archive. This assigns every tracked markdown file to a layer
using signals measured from the tree -- path, document structure, link
degree and git staleness -- and then prices the resulting context.

**Classification is by structure, not by reading comprehension.** A file
is called a decision because it carries an ADR header, not because this
script understood it. Files whose layer cannot be decided from structure
are assigned UNKNOWN and counted, rather than guessed into a bucket.

**The budget is the point.** L1-L5 are indexes: one row per item, not the
item itself. What makes <5k feasible is that a campaign contributes a line,
not a document. This script computes what that costs at the corpus's real
item counts rather than assuming a number.

**Dependency note.** This script needs `tiktoken`, which is deliberately
NOT added to `pyproject.toml`: it is used for a one-off audit, not by the
package, and adding it would put a tokenizer in the dependency graph of a
trading system that has no use for one. Install it into the venv to re-run:
`uv pip install --python apps/core/.venv/bin/python tiktoken`.
"""

from __future__ import annotations

import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple

import tiktoken  # type: ignore[import-not-found]

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p601"
ENCODING = tiktoken.get_encoding("cl100k_base")

# Per-row budgets for the index layers, measured from real sample rows
# written below rather than guessed.
L1_SAMPLE = """\
objective: first funded-account payout
bottleneck: cannot separate absent edge from blind test (P600, MEASURED)
strategy: calibrate the instrument before searching further
priorities: 1 planted-effect power test  2 real broker cost  3 hold deployment
updated: 2026-09-22 by P600
"""

L2_SAMPLE = """\
F-014 | TSMOM not supported on 13 instruments, p=0.2309 | MEASURED \
| p500/tsmom.json | 2567 blocks | 2026-09-21 | ACTIVE
"""

L3_SAMPLE = """\
Q-003 | Can the pipeline detect a planted 2%/yr effect? | P1 | OPEN \
| run p601 planted-effect harness
"""

L4_SAMPLE = """\
C-P500 | pre-registered TSMOM test | NOT SUPPORTED | p500/tsmom.json \
| do not re-run on expanded universe
"""

L5_VERBOSE = """\
D-0042 | 2026-09-21 | adopt OANDA practice endpoint | wire-verified 401 \
| p404/contact.json | ACTIVE
"""

L5_SAMPLE = """\
D-0042 2026-09-21 adopt OANDA practice endpoint ACTIVE
"""
"""The chosen L5 row: id, date, title, status.

The evidence pointer and rationale are deliberately NOT in the index. They
live in the decision file and are fetched only when a decision is actually
being revisited, which is rare. Carrying them in every session's context
costs 508 tokens and buys nothing most sessions use -- see the sensitivity
table this script prints.
"""


class Assignment(NamedTuple):
    path: str
    layer: str
    reason: str
    tokens: int
    days_stale: int
    inbound: int


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout


def tokens_of(text: str) -> int:
    return len(ENCODING.encode(text, disallowed_special=()))


def classify(path: str, text: str) -> tuple[str, str]:
    """Assign a layer from structure alone. UNKNOWN when structure is silent."""
    head = text[:2000]

    if re.search(r"^\|\s*ADR ID\s*\|", head, re.MULTILINE):
        return "L5", "carries an ADR header table"
    if path.startswith("docs/adr/"):
        return "L5", "lives in docs/adr"

    if path.startswith("docs/evidence/"):
        if "/archive-" in path:
            return "L6", "already filed under an archive directory"
        return "L4", "an experiment write-up under docs/evidence"

    if path in {"ROADMAP.md", "VISION.md"}:
        return "L1", "states objective and direction"

    if re.search(
        r"^#+\s*(open questions|unresolved|next steps)",
        text,
        re.MULTILINE | re.IGNORECASE,
    ):
        return "L3", "contains an open-questions section"

    if path.startswith("docs/") and re.match(r"docs/\d{2}-", path):
        return "L6", "numbered specification document"

    if path.endswith("README.md"):
        return "L6", "README - navigational, superseded by the index layers"

    if path.startswith(("apps/", "packages/")):
        return "L6", "module-level documentation"

    return "UNKNOWN", "structure does not determine a layer"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    inventory = json.loads((OUT / "inventory.json").read_text(encoding="utf-8"))
    by_path = {d["path"]: d for d in inventory["documents"]}

    assignments: list[Assignment] = []
    for rel, record in by_path.items():
        text = (ROOT / rel).read_text(encoding="utf-8", errors="ignore")
        layer, reason = classify(rel, text)
        assignments.append(
            Assignment(
                path=rel,
                layer=layer,
                reason=reason,
                tokens=record["tokens"],
                days_stale=record["days_since_commit"],
                inbound=record["inbound"],
            )
        )

    print("=" * 76)
    print("ARCHITECTURE ANALYSIS - WHICH FILES BECOME WHICH LAYER")
    print("=" * 76)
    groups: dict[str, list[Assignment]] = defaultdict(list)
    for a in assignments:
        groups[a.layer].append(a)

    total_tokens = sum(a.tokens for a in assignments)
    print(f"{'layer':<9}{'files':>7}{'tokens':>11}{'share':>8}  meaning")
    meaning = {
        "L1": "mission state",
        "L2": "validated findings",
        "L3": "active questions",
        "L4": "campaign registry",
        "L5": "decision registry",
        "L6": "archive",
        "UNKNOWN": "structure does not decide",
    }
    for layer in ("L1", "L2", "L3", "L4", "L5", "L6", "UNKNOWN"):
        group = groups.get(layer, [])
        tok = sum(a.tokens for a in group)
        print(
            f"{layer:<9}{len(group):>7}{tok:>11,}{tok / total_tokens * 100:>7.1f}%"
            f"  {meaning[layer]}"
        )

    print()
    print("  NOTE: no file classifies as L2. Findings are not documents -- they")
    print("  are claims INSIDE campaign write-ups, so L2 must be EXTRACTED from")
    print("  L4 rather than mapped from any file. That is a migration cost, and")
    print("  it is the only layer that cannot be populated mechanically.")

    unknown = groups.get("UNKNOWN", [])
    if unknown:
        print()
        print(f"  UNKNOWN files ({len(unknown)}), largest first:")
        for a in sorted(unknown, key=lambda x: -x.tokens)[:10]:
            print(f"    {a.tokens:>8,}  {a.path}")

    # --------------------------------------------------------- the budget
    print()
    print("=" * 76)
    print("G. TOKEN BUDGET FOR CURRENT_AURUM_STATE.md")
    print("=" * 76)

    campaigns = len(
        {
            a.path.split("/")[2]
            for a in groups.get("L4", [])
            if len(a.path.split("/")) > 2
        }
    )
    decisions = len(
        [a for a in groups.get("L5", []) if not a.path.endswith("README.md")]
    )

    l1 = tokens_of(L1_SAMPLE)
    l2_row = tokens_of(L2_SAMPLE)
    l3_row = tokens_of(L3_SAMPLE)
    l4_row = tokens_of(L4_SAMPLE)
    l5_row = tokens_of(L5_SAMPLE)

    # Finding and question counts are NOT measurable from structure; they
    # are design parameters. Stated as such.
    findings_budget = 25
    questions_budget = 10

    rows = [
        ("L1 mission state", 1, l1, l1),
        ("L2 findings (design cap)", findings_budget, l2_row, findings_budget * l2_row),
        (
            "L3 questions (design cap)",
            questions_budget,
            l3_row,
            questions_budget * l3_row,
        ),
        ("L4 campaigns (measured)", campaigns, l4_row, campaigns * l4_row),
        ("L5 decisions (measured)", decisions, l5_row, decisions * l5_row),
        ("L6 archive (pointer only)", 0, 0, 0),
    ]
    print(f"{'layer':<28}{'items':>7}{'tok/row':>9}{'total':>9}")
    for label, count, per, tot in rows:
        print(f"{label:<28}{count:>7}{per:>9}{tot:>9,}")
    subtotal = sum(r[3] for r in rows)
    overhead = 350  # headings, rules, provenance line
    print(f"{'  headings and provenance':<28}{'':>7}{'':>9}{overhead:>9,}")
    print(f"{'  TOTAL':<28}{'':>7}{'':>9}{subtotal + overhead:>9,}")
    print()
    target = 5000
    verdict = "WITHIN" if subtotal + overhead <= target else "OVER"
    print(f"  Against the brief's <{target:,} token target: {verdict}")
    if subtotal + overhead > target:
        over = subtotal + overhead - target
        print(
            f"  Over by {over:,}. L5 is the pressure: {decisions} decisions at "
            f"{l5_row} tokens each."
        )
        keep = (
            target
            - overhead
            - l1
            - findings_budget * l2_row
            - questions_budget * l3_row
            - campaigns * l4_row
        ) // l5_row
        print(
            f"  Fits if L5 carries only the {max(0, keep)} decisions whose "
            f"status is still ACTIVE, with the rest in L6."
        )

    # Sensitivity: the row format is the only lever that closes the gap,
    # because ADR status cannot trim L5 (measured: 64 of 66 are Approved).
    print()
    print("  L5 ROW-FORMAT SENSITIVITY (the only lever that closes the gap)")
    fixed = l1 + findings_budget * l2_row + questions_budget * l3_row
    fixed += campaigns * l4_row + overhead
    variants = {
        "verbose (id/date/title/why/evidence/status)": tokens_of(L5_VERBOSE),
        "terse (id/date/title/status) - CHOSEN": l5_row,
    }
    print(f"{'L5 row format':<46}{'tok/row':>9}{'total':>9}")
    sensitivity = []
    for label, per in variants.items():
        total = fixed + decisions * per
        sensitivity.append(
            {
                "format": label,
                "tokens_per_row": per,
                "total": total,
                "within_target": total <= target,
            }
        )
        print(
            f"{label:<46}{per:>9}{total:>9,}"
            f"  {'WITHIN' if total <= target else 'OVER'}"
        )
    print()
    print("  Rationale and evidence pointers stay in the decision FILE, not the")
    print("  index. They are needed when a decision is revisited, which is rare;")
    print("  carrying them every session costs 508 tokens for no routine gain.")

    result = {
        "l5_sensitivity": sensitivity,
        "caveats": {
            "classification": (
                "by document structure only; files whose structure is silent "
                "are UNKNOWN, not guessed"
            ),
            "l2": (
                "no file maps to L2 - findings are claims inside campaign "
                "write-ups and must be extracted, which is manual"
            ),
            "counts": (
                "campaign and decision counts are MEASURED; finding and "
                "question caps are DESIGN PARAMETERS, not measurements"
            ),
        },
        "layers": {
            layer: {
                "files": len(group),
                "tokens": sum(a.tokens for a in group),
                "paths": [a.path for a in group],
            }
            for layer, group in groups.items()
        },
        "budget": {
            "rows": [
                {"layer": label, "items": count, "tokens_per_row": per, "total": tot}
                for label, count, per, tot in rows
            ],
            "overhead": overhead,
            "total": subtotal + overhead,
            "target": target,
            "within_target": subtotal + overhead <= target,
            "measured_campaigns": campaigns,
            "measured_decisions": decisions,
        },
    }
    path = OUT / "layers.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
