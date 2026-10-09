"""P602: an upper bound on any state file's effect, computed before testing.

P601 left H1 unproven. Before designing an experiment to test it, this
script asks what the largest possible true effect could be -- because an
experiment whose detectable effect exceeds the maximum possible effect
cannot return a useful answer, whatever it costs to run.

**The decomposition.** Work done immediately after a context reset splits
in two:

* GLOBAL - questions a generated state file could answer: which branch,
  what was committed, which milestone is current, what the bottleneck is,
  where evidence lives, whether the tree is clean.
* TASK-LOCAL - re-reading the specific source, script or output the
  in-flight task concerns. A state file cannot supply these, because it
  cannot know which task a future reset will interrupt.

**A state file can only ever remove the GLOBAL share.** That share,
measured on real post-reset behaviour, is the ceiling on H1's effect.

**Classification is by command shape, stated below and applied
mechanically.** It is not a reading of intent. Commands that match no rule
are counted UNCLASSIFIED rather than assigned, and the ceiling is reported
as a range that assumes they are all global at one end and all task-local
at the other.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p602"
TRANSCRIPTS = Path("/root/.claude/projects/-home-user-AURUM-THE-ZENNIN-")

ORIENTATION_TURNS = 12
"""Turns after a reset counted as the orientation window. Chosen before
looking at the split, on the grounds that P601's ramp is already steep by
turn 10 and flattens after."""

# Mechanical rules. Order matters: first match wins.
GLOBAL_PATTERNS = (
    (r"\bgit (log|status|branch|show|diff --stat|rev-list)\b", "git state"),
    (r"\bls\b[^|;&]*docs/(evidence|adr)", "where evidence lives"),
    (r"\bgit ls-files\b", "repository inventory"),
    (r"(cat|head|sed -n)[^|;&]*docs/evidence/[a-z0-9-]+/00-", "milestone headline"),
    (r"(cat|head|sed -n)[^|;&]*(ROADMAP|VISION|ARCHITECTURE)\.md", "direction"),
    (r"\b(lint-imports|ruff check|mypy|black --check)\b", "gate status"),
    (r"\bpytest\b[^|;&]*(-q|--co)", "suite status"),
)

TASK_LOCAL_PATTERNS = (
    (r"/tmp/|scratchpad", "scratch output"),
    (r"(cat|head|sed -n|grep)[^|;&]*src/aurum_core/", "source file"),
    (r"(cat|head|sed -n|grep)[^|;&]*(tests?/|test_)", "test file"),
    (r"(cat|head|sed -n|grep)[^|;&]*scripts/research/", "research script"),
    (r"\bpython[0-9.]*\b[^|;&]*scripts/research/", "running a study"),
    (r"\.(json|csv|yaml|png|txt)\b", "data or output file"),
    (r"\bgrep\b", "symbol search"),
)


class Split(NamedTuple):
    reset_index: int
    global_: int
    task_local: int
    unclassified: int


def classify(command: str) -> tuple[str, str]:
    for pattern, label in GLOBAL_PATTERNS:
        if re.search(pattern, command):
            return "global", label
    for pattern, label in TASK_LOCAL_PATTERNS:
        if re.search(pattern, command):
            return "task_local", label
    return "unclassified", "no rule matched"


def turns() -> list[tuple[int, list[str]]]:
    out: list[tuple[int, list[str]]] = []
    if not TRANSCRIPTS.is_dir():
        return out
    for path in sorted(TRANSCRIPTS.glob("*.jsonl")):
        with path.open(encoding="utf-8", errors="ignore") as handle:
            for line in handle:
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if record.get("type") != "assistant":
                    continue
                message = record.get("message", {})
                usage = message.get("usage")
                if not isinstance(usage, dict):
                    continue
                context = (
                    int(usage.get("input_tokens", 0) or 0)
                    + int(usage.get("cache_read_input_tokens", 0) or 0)
                    + int(usage.get("cache_creation_input_tokens", 0) or 0)
                )
                commands = [
                    str((block.get("input") or {}).get("command", ""))
                    for block in message.get("content") or []
                    if isinstance(block, dict)
                    and block.get("type") == "tool_use"
                    and block.get("name") == "Bash"
                ]
                out.append((context, commands))
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    data = turns()
    if not data:
        print("UNKNOWN - no transcript available.")
        (OUT / "ceiling.json").write_text(
            json.dumps({"status": "UNKNOWN"}, indent=1) + "\n", encoding="utf-8"
        )
        return

    resets = [0] + [
        i
        for i in range(1, len(data))
        if data[i - 1][0] > 300_000 and 0 < data[i][0] < 100_000
    ]

    splits: list[Split] = []
    reasons: Counter[str] = Counter()
    unmatched: list[str] = []
    for start in resets:
        counts = {"global": 0, "task_local": 0, "unclassified": 0}
        for _, commands in data[start : start + ORIENTATION_TURNS]:
            for command in commands:
                if not command.strip():
                    continue
                kind, label = classify(command)
                counts[kind] += 1
                reasons[f"{kind}: {label}"] += 1
                if kind == "unclassified" and len(unmatched) < 12:
                    unmatched.append(command.strip()[:90])
        splits.append(
            Split(start, counts["global"], counts["task_local"], counts["unclassified"])
        )

    total_global = sum(s.global_ for s in splits)
    total_local = sum(s.task_local for s in splits)
    total_unknown = sum(s.unclassified for s in splits)
    total = total_global + total_local + total_unknown

    print("=" * 74)
    print(f"ORIENTATION SPLIT - FIRST {ORIENTATION_TURNS} TURNS AFTER EACH RESET")
    print("=" * 74)
    print(f"{'reset at':>10}{'global':>9}{'task-local':>12}{'unclassified':>14}")
    for split in splits:
        print(
            f"{split.reset_index:>10}{split.global_:>9}{split.task_local:>12}"
            f"{split.unclassified:>14}"
        )
    print(f"{'TOTAL':>10}{total_global:>9}{total_local:>12}{total_unknown:>14}")
    print()
    print(f"  commands classified              {total}")
    print(f"  global share (all-unknown-local) {total_global / total:>10.1%}")
    print(
        f"  global share (all-unknown-global)"
        f"{(total_global + total_unknown) / total:>10.1%}"
    )

    print()
    print("  what the rules matched:")
    for label, count in reasons.most_common(10):
        print(f"    {count:>4}  {label}")
    if unmatched:
        print()
        print("  sample of UNCLASSIFIED commands (counted, never assigned):")
        for command in unmatched[:6]:
            print(f"    {command}")

    # The ceiling, applied to P601's measured ramp.
    ramp_mean = 41_782
    low = total_global / total
    high = (total_global + total_unknown) / total
    print()
    print("=" * 74)
    print("THE CEILING ON H1")
    print("=" * 74)
    print(f"  measured mean ramp (P602 power.py)      {ramp_mean:>10,}")
    print(f"  global share, lower bound               {low:>10.1%}")
    print(f"  global share, upper bound               {high:>10.1%}")
    print(
        f"  LARGEST POSSIBLE REDUCTION              "
        f"{ramp_mean * low:>10,.0f} - {ramp_mean * high:,.0f}"
    )
    print()
    print("  This assumes a state file removes the ENTIRE global share, which")
    print("  is itself optimistic: it must be read, and reading it costs")
    print("  tokens that count against the saving.")

    result = {
        "caveats": {
            "classification": (
                "by command shape, applied mechanically; unmatched commands "
                "are counted as UNCLASSIFIED and never assigned"
            ),
            "ceiling_is_optimistic": (
                "assumes the state file removes the entire global share and "
                "ignores the cost of reading it"
            ),
            "n": f"{len(splits)} resets, one session",
        },
        "orientation_turns": ORIENTATION_TURNS,
        "splits": [s._asdict() for s in splits],
        "totals": {
            "global": total_global,
            "task_local": total_local,
            "unclassified": total_unknown,
            "global_share_low": round(low, 4),
            "global_share_high": round(high, 4),
        },
        "ceiling": {
            "ramp_mean": ramp_mean,
            "max_reduction_low": round(ramp_mean * low),
            "max_reduction_high": round(ramp_mean * high),
        },
        "rule_hits": dict(reasons.most_common(20)),
    }
    path = OUT / "ceiling.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
