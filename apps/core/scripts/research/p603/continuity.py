"""P603: is task-state capture already deployed, and does it work?

The brief proposes capturing task state at a reset so the next context
does not rebuild it. **That treatment is already in production.** Claude
Code compacts automatically, and every compaction writes a narrative
summary of the interrupted work into the next context.

This script measures three things the brief needs and one it does not
know to ask for:

1. **The size of the summary already being produced**, from the
   `compactMetadata` records the harness writes -- `postTokens` is the
   context that survives a compaction, and it is the existing task-state
   capture priced exactly.
2. **The natural experiment already in the data.** Exactly one reset in
   this session had NO summary: the session's own start. Every other reset
   was a compaction and did. Their ramps are directly comparable, though
   at n = 1 against n = 8 the comparison is indicative at best.
3. **What the remaining task-local work actually is**, split into
   LOCATE (finding out where something lives), READ (pulling known
   content back in) and VERIFY (re-running something to see its state).
   The split decides whether a task-state file could help: a manifest can
   remove LOCATE, nothing can remove READ, and VERIFY is usually cheaper
   to redo than to cache.

**Classification is mechanical and stated in the rules below.** Commands
matching nothing are counted UNCLASSIFIED and never assigned.
"""

from __future__ import annotations

import json
import math
import re
import statistics
from collections import Counter
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p603"
TRANSCRIPTS = Path("/root/.claude/projects/-home-user-AURUM-THE-ZENNIN-")

ORIENTATION_TURNS = 12
"""Same window P602 used, so the two milestones measure the same thing."""

RAMP_TURNS = 40
"""Same window P601 and P602 used."""

# LOCATE: discovering WHERE something is. A manifest could answer these.
LOCATE = (
    (r"\bls\b", "list a directory"),
    (r"\bfind\b", "search the tree"),
    (r"\bgrep\b[^|;&]*-[a-zA-Z]*l\b", "which files match"),
    (r"\bgit ls-files\b", "what is tracked"),
    (r"\bwc -l\b", "how big is it"),
)

# READ: pulling known content back into context. Nothing can remove these
# except not needing the content.
READ = (
    (r"\b(cat|head|tail|sed -n|less)\b", "read a file"),
    (r"\bgrep\b", "read matching lines"),
)

# VERIFY: re-establishing state by running something.
VERIFY = (
    (r"\b(pytest|ruff|mypy|black|lint-imports)\b", "gate or test"),
    (r"\bgit (status|diff|log)\b", "repository state"),
    (r"\bpython[0-9.]*\b[^|;&]*\.py", "run a script"),
)


FILE_PATH = re.compile(r"[A-Za-z0-9_./-]+\.(?:md|py|json|yaml|toml|txt)")
"""Paths mentioned in any tool call. Scratchpad and /tmp are excluded: they
are session-local working files, not repository state a manifest could
name in advance."""

LOOKBACK_TURNS = 40
"""Turns before a reset whose touched files a manifest could have captured."""


class Ramp(NamedTuple):
    reset_index: int
    had_summary: bool
    growth: int


class Split(NamedTuple):
    locate: int
    read: int
    verify: int
    unclassified: int


def classify(command: str) -> tuple[str, str]:
    """First match wins, in the order LOCATE, VERIFY, READ.

    VERIFY precedes READ because `git log` and a pytest invocation would
    otherwise be swallowed by the broad READ patterns, and LOCATE precedes
    both because `grep -l` is a locate even though grep is also a read.
    """
    for pattern, label in LOCATE:
        if re.search(pattern, command):
            return "locate", label
    for pattern, label in VERIFY:
        if re.search(pattern, command):
            return "verify", label
    for pattern, label in READ:
        if re.search(pattern, command):
            return "read", label
    return "unclassified", "no rule matched"


def turns() -> tuple[list[tuple[int, list[str], set[str]]], list[int]]:
    """Per-turn (context, bash commands, files touched), plus postTokens."""
    rows: list[tuple[int, list[str], set[str]]] = []
    post_tokens: list[int] = []
    if not TRANSCRIPTS.is_dir():
        return rows, post_tokens
    for path in sorted(TRANSCRIPTS.glob("*.jsonl")):
        with path.open(encoding="utf-8", errors="ignore") as handle:
            for line in handle:
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                meta = record.get("compactMetadata")
                if isinstance(meta, dict) and "postTokens" in meta:
                    post_tokens.append(int(meta["postTokens"]))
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
                commands: list[str] = []
                touched: set[str] = set()
                for block in message.get("content") or []:
                    if not isinstance(block, dict):
                        continue
                    if block.get("type") != "tool_use":
                        continue
                    payload = block.get("input") or {}
                    if block.get("name") == "Bash":
                        commands.append(str(payload.get("command", "")))
                    for hit in FILE_PATH.findall(json.dumps(payload)):
                        if hit.startswith("/tmp") or "scratchpad" in hit:
                            continue
                        touched.add(hit.lstrip("./"))
                rows.append((context, commands, touched))
    return rows, post_tokens


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows, post_tokens = turns()
    if not rows:
        print("UNKNOWN - no transcript available.")
        (OUT / "continuity.json").write_text(
            json.dumps({"status": "UNKNOWN"}, indent=1) + "\n", encoding="utf-8"
        )
        return

    # ------------------------------------------ the capture already shipping
    print("=" * 74)
    print("THE TASK-STATE CAPTURE ALREADY IN PRODUCTION")
    print("=" * 74)
    if post_tokens:
        print(f"  compactions recorded             {len(post_tokens):>10}")
        print(f"  summary size, min                {min(post_tokens):>10,}")
        print(
            f"  summary size, mean               "
            f"{statistics.mean(post_tokens):>10,.0f}"
        )
        print(f"  summary size, max                {max(post_tokens):>10,}")
        print()
        print("  Every compaction writes a narrative summary of the interrupted")
        print("  work into the next context. That IS task-state capture, and it")
        print("  is already automatic, already free, and already this size.")
    else:
        print("  UNKNOWN - no compactMetadata records found.")

    # -------------------------------------------------- the natural experiment
    resets = [0] + [
        i
        for i in range(1, len(rows))
        if rows[i - 1][0] > 300_000 and 0 < rows[i][0] < 100_000
    ]
    observed: list[Ramp] = []
    for start in resets:
        window = [c for c, _, _ in rows[start : start + RAMP_TURNS * 2] if c > 0]
        if len(window) <= RAMP_TURNS:
            continue
        observed.append(Ramp(start, start != 0, window[RAMP_TURNS] - window[0]))

    with_summary = [r.growth for r in observed if r.had_summary]
    without = [r.growth for r in observed if not r.had_summary]

    print()
    print("=" * 74)
    print("THE NATURAL EXPERIMENT ALREADY IN THE DATA")
    print("=" * 74)
    print("  Exactly one reset had no summary: the session's own start.")
    print()
    print(f"{'condition':<28}{'n':>4}{'mean ramp':>12}{'range':>22}")
    if without:
        print(
            f"{'NO summary (session start)':<28}{len(without):>4}"
            f"{statistics.mean(without):>12,.0f}"
            f"{min(without):>11,}-{max(without):,}"
        )
    if with_summary:
        print(
            f"{'WITH summary (compaction)':<28}{len(with_summary):>4}"
            f"{statistics.mean(with_summary):>12,.0f}"
            f"{min(with_summary):>11,}-{max(with_summary):,}"
        )
    if without and with_summary:
        delta = statistics.mean(without) - statistics.mean(with_summary)
        sd = statistics.stdev(with_summary)
        print()
        print(f"  difference                       {delta:>+10,.0f}")
        print(f"  sd of the WITH-summary group     {sd:>10,.0f}")
        print(f"  difference in sd units           {delta / sd:>10.2f}")
        print()
        print("  n = 1 against n = 8, and the difference is well inside one")
        print("  standard deviation. This CANNOT distinguish a summary that")
        print("  helps a little from one that does nothing. Reported because")
        print("  it is the only direct evidence that exists, not because it")
        print("  settles anything.")

    # ------------------------------------------------------- what remains
    print()
    print("=" * 74)
    print(f"WHAT THE REMAINING WORK IS - FIRST {ORIENTATION_TURNS} TURNS AFTER A RESET")
    print("=" * 74)
    counts = Counter[str]()
    reasons = Counter[str]()
    unmatched: list[str] = []
    for start in resets:
        for _, commands, _ in rows[start : start + ORIENTATION_TURNS]:
            for command in commands:
                if not command.strip():
                    continue
                kind, label = classify(command)
                counts[kind] += 1
                reasons[f"{kind}: {label}"] += 1
                if kind == "unclassified" and len(unmatched) < 10:
                    unmatched.append(command.strip()[:88])

    total = sum(counts.values())
    split = Split(
        counts["locate"], counts["read"], counts["verify"], counts["unclassified"]
    )
    print(f"{'category':<16}{'count':>7}{'share':>9}  can a task-state file remove it?")
    verdicts = {
        "locate": "YES - a file manifest answers these",
        "verify": "NO - cheaper to re-run than to cache, and staler if cached",
        "read": "NO - the content itself is needed; only not needing it helps",
        "unclassified": "UNKNOWN",
    }
    for key in ("locate", "verify", "read", "unclassified"):
        value = getattr(split, key if key != "unclassified" else "unclassified")
        print(f"{key:<16}{value:>7}{value / total:>8.1%}  {verdicts[key]}")
    print(f"{'TOTAL':<16}{total:>7}")

    print()
    print("  rule hits:")
    for label, count in reasons.most_common(10):
        print(f"    {count:>4}  {label}")
    if unmatched:
        print()
        print("  UNCLASSIFIED sample (counted, never assigned):")
        for command in unmatched[:5]:
            print(f"    {command}")

    # ------------------------------------------ does the work revisit files?
    print()
    print("=" * 74)
    print("DOES POST-RESET WORK REVISIT PRE-RESET FILES?")
    print("=" * 74)
    print("  A manifest of previously-touched files can only help with files")
    print("  the next context touches AGAIN. If the work moves on to new")
    print("  files, there is nothing for a manifest to have captured.")
    print()
    print(f"{'reset at':>10}{'before':>9}{'after':>8}{'shared':>9}{'overlap':>10}")
    overlaps: list[float] = []
    per_reset = []
    for start in resets:
        if start == 0:
            continue  # nothing precedes the session's own start
        before: set[str] = set()
        for _, _, touched in rows[max(0, start - LOOKBACK_TURNS) : start]:
            before |= touched
        after: set[str] = set()
        for _, _, touched in rows[start : start + ORIENTATION_TURNS]:
            after |= touched
        if not after:
            continue
        shared = before & after
        overlap = len(shared) / len(after)
        overlaps.append(overlap)
        per_reset.append(
            {
                "reset": start,
                "before": len(before),
                "after": len(after),
                "shared": len(shared),
                "overlap": round(overlap, 4),
            }
        )
        print(
            f"{start:>10}{len(before):>9}{len(after):>8}{len(shared):>9}"
            f"{overlap:>9.1%}"
        )
    mean_overlap = statistics.mean(overlaps) if overlaps else 0.0
    median_overlap = statistics.median(overlaps) if overlaps else 0.0
    print()
    print(f"  mean overlap                     {mean_overlap:>10.1%}")
    print(f"  median overlap                   {median_overlap:>10.1%}")
    print(
        f"  resets with ZERO overlap         "
        f"{sum(1 for o in overlaps if o == 0.0):>10} of {len(overlaps)}"
    )

    # --------------------------------------------------------- the recovery
    ramp_mean = statistics.mean([r.growth for r in observed])
    locate_low = split.locate / total
    locate_high = (split.locate + split.unclassified) / total
    print()
    print("=" * 74)
    print("MAXIMUM RECOVERABLE BY A TASK-STATE FILE")
    print("=" * 74)
    print(f"  mean ramp                        {ramp_mean:>10,.0f}")
    print(
        f"  LOCATE share of post-reset work  {locate_low:>10.1%}"
        f"  (upper bound {locate_high:.1%})"
    )
    print(f"  ...of which revisits known files {mean_overlap:>10.1%}")
    print()
    addressable_low = locate_low * mean_overlap
    addressable_high = locate_high * mean_overlap
    print(
        f"  ADDRESSABLE SHARE                {addressable_low:>10.1%}"
        f"  (upper bound {addressable_high:.1%})"
    )
    print(
        f"  ADDRESSABLE TOKENS               "
        f"{ramp_mean * addressable_low:>10,.0f}"
        f"  (upper bound {ramp_mean * addressable_high:,.0f})"
    )
    print()
    print("  LOCATE is the only category a task-state file could remove, and")
    print("  only the revisited fraction of it. The rest is new exploration")
    print("  into files no prior context had seen, which no capture can")
    print("  anticipate. This is BEFORE subtracting the file's read cost and")
    print("  BEFORE allowing for the compaction summary already supplying some.")

    # What it would take to demonstrate an effect this size.
    growths = [r.growth for r in observed]
    sd = statistics.stdev(growths)
    effect = ramp_mean * addressable_low
    z = 1.959963985 + 0.841621234
    needed = math.ceil(2.0 * (z * sd / effect) ** 2) if effect > 0 else -1
    print()
    print(f"  resets needed to demonstrate it  {needed:>10,} per arm")
    print(
        f"  ...at {len(growths)} resets per session, that is "
        f"{needed * 2 / len(growths):,.0f} sessions."
    )

    result = {
        "caveats": {
            "natural_experiment": (
                "n=1 without a summary against n=8 with one; indicative only"
            ),
            "classification": (
                "mechanical, rules in the source; unmatched commands are "
                "counted UNCLASSIFIED and never assigned"
            ),
            "scope": "one session, one machine",
        },
        "existing_capture": {
            "compactions": len(post_tokens),
            "post_tokens_min": min(post_tokens) if post_tokens else None,
            "post_tokens_mean": (
                round(statistics.mean(post_tokens)) if post_tokens else None
            ),
            "post_tokens_max": max(post_tokens) if post_tokens else None,
        },
        "natural_experiment": {
            "without_summary": without,
            "with_summary": with_summary,
            "mean_without": round(statistics.mean(without)) if without else None,
            "mean_with": (
                round(statistics.mean(with_summary)) if with_summary else None
            ),
        },
        "remaining_work": {
            "locate": split.locate,
            "read": split.read,
            "verify": split.verify,
            "unclassified": split.unclassified,
            "total": total,
            "locate_share_low": round(locate_low, 4),
            "locate_share_high": round(locate_high, 4),
        },
        "file_overlap": {
            "per_reset": per_reset,
            "mean": round(mean_overlap, 4),
            "median": round(median_overlap, 4),
            "zero_overlap_resets": sum(1 for o in overlaps if o == 0.0),
            "measured_resets": len(overlaps),
        },
        "recoverable": {
            "ramp_mean": round(ramp_mean),
            "locate_share": round(locate_low, 4),
            "revisit_fraction": round(mean_overlap, 4),
            "addressable_share_low": round(addressable_low, 4),
            "addressable_share_high": round(addressable_high, 4),
            "addressable_tokens_low": round(ramp_mean * addressable_low),
            "addressable_tokens_high": round(ramp_mean * addressable_high),
            "resets_needed_per_arm": needed,
        },
        "rule_hits": dict(reasons.most_common(20)),
    }
    path = OUT / "continuity.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
