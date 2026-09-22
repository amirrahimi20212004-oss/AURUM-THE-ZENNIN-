"""P601 part 2: what an AI session on this repository actually costs.

The brief lists "current AI context" as UNKNOWN and asks what is
repeatedly injected. Both are measurable here, because Claude Code writes
a JSONL transcript that records the real per-turn token accounting the API
returned -- not an estimate from a tokenizer, the actual billed numbers.

**Context size per turn** is `input_tokens + cache_read_input_tokens +
cache_creation_input_tokens`. Cache reads are still context: the model
attends over them, they are merely cheaper to send.

**What this can and cannot see.** It reads whatever transcripts exist on
this machine. If only one session's transcript is present, the result
describes that session and generalises no further, and the script says so
rather than implying a fleet average.

**Privacy.** Only paths, command verbs, counts and token totals are
emitted. No message content, no tool output and no file content is written
to the result, because the transcript contains secrets that must not reach
the repository.
"""

from __future__ import annotations

import json
import re
import statistics
from collections import Counter
from pathlib import Path
from typing import Any, NamedTuple

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p601"
TRANSCRIPTS = Path("/root/.claude/projects/-home-user-AURUM-THE-ZENNIN-")

# Commands whose argument is a file the model is pulling into context.
READERS = re.compile(
    r"\b(?:cat|head|tail|sed|less|more|bat)\b[^|;&]*?"
    r"([A-Za-z0-9_./-]+\.(?:md|py|json|toml|txt|yaml|yml|ini|cfg))"
)


class Turn(NamedTuple):
    # Not `index`: that name shadows tuple.index on a NamedTuple.
    turn_index: int
    context_tokens: int
    output_tokens: int
    cache_read: int
    cache_creation: int


def transcripts() -> list[Path]:
    if not TRANSCRIPTS.is_dir():
        return []
    return sorted(TRANSCRIPTS.glob("*.jsonl"))


def parse(path: Path) -> tuple[list[Turn], Counter[str], Counter[str], int]:
    turns: list[Turn] = []
    reads: Counter[str] = Counter()
    verbs: Counter[str] = Counter()
    tool_results = 0

    with path.open(encoding="utf-8", errors="ignore") as handle:
        for line in handle:
            try:
                record: dict[str, Any] = json.loads(line)
            except json.JSONDecodeError:
                continue

            if record.get("type") == "assistant":
                message = record.get("message", {})
                usage = message.get("usage")
                if isinstance(usage, dict):
                    ctx = (
                        int(usage.get("input_tokens", 0) or 0)
                        + int(usage.get("cache_read_input_tokens", 0) or 0)
                        + int(usage.get("cache_creation_input_tokens", 0) or 0)
                    )
                    turns.append(
                        Turn(
                            turn_index=len(turns),
                            context_tokens=ctx,
                            output_tokens=int(usage.get("output_tokens", 0) or 0),
                            cache_read=int(
                                usage.get("cache_read_input_tokens", 0) or 0
                            ),
                            cache_creation=int(
                                usage.get("cache_creation_input_tokens", 0) or 0
                            ),
                        )
                    )
                for block in message.get("content") or []:
                    if not isinstance(block, dict):
                        continue
                    if block.get("type") != "tool_use":
                        continue
                    name = block.get("name")
                    payload = block.get("input") or {}
                    if name == "Read":
                        target = payload.get("file_path")
                        if isinstance(target, str):
                            reads[_rel(target)] += 1
                            verbs["Read"] += 1
                    elif name == "Bash":
                        command = payload.get("command")
                        if isinstance(command, str):
                            head = command.strip().split()
                            if head:
                                verbs[head[0]] += 1
                            for match in READERS.findall(command):
                                reads[_rel(match)] += 1

            if record.get("type") == "user":
                for block in record.get("message", {}).get("content") or []:
                    if isinstance(block, dict) and block.get("type") == "tool_result":
                        tool_results += 1

    return turns, reads, verbs, tool_results


def _rel(path: str) -> str:
    """Repository-relative where possible; otherwise the bare path."""
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return path


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = transcripts()

    print("=" * 76)
    print("MEASURED AI SESSION COST (from Claude Code's own transcripts)")
    print("=" * 76)
    if not files:
        print("  UNKNOWN - no transcript found at")
        print(f"  {TRANSCRIPTS}")
        print("  Every figure below would be invented. Reporting UNKNOWN.")
        (OUT / "context.json").write_text(
            json.dumps({"status": "UNKNOWN", "reason": "no transcripts"}, indent=1)
            + "\n",
            encoding="utf-8",
        )
        return

    print(f"  transcripts found                {len(files)}")
    print("  NOTE: this is the session history present on THIS machine. It")
    print("  describes these sessions and does not generalise beyond them.")
    print()

    all_turns: list[Turn] = []
    reads: Counter[str] = Counter()
    verbs: Counter[str] = Counter()
    results = 0
    for transcript in files:
        turns, file_reads, file_verbs, count = parse(transcript)
        all_turns.extend(turns)
        reads.update(file_reads)
        verbs.update(file_verbs)
        results += count

    contexts = [t.context_tokens for t in all_turns]
    print(f"  assistant turns with usage       {len(all_turns):,}")
    print(f"  tool results returned            {results:,}")
    print()
    print("  CONTEXT SIZE PER TURN (real billed tokens, not an estimate)")
    print(f"    median                         {statistics.median(contexts):>10,.0f}")
    print(f"    mean                           {statistics.mean(contexts):>10,.0f}")
    print(
        f"    p90                            "
        f"{statistics.quantiles(contexts, n=10)[8]:>10,.0f}"
    )
    print(f"    maximum                        {max(contexts):>10,}")
    print(f"    minimum                        {min(contexts):>10,}")
    print()
    total_ctx = sum(contexts)
    total_cache = sum(t.cache_read for t in all_turns)
    print(f"    total context processed        {total_ctx:>10,}")
    print(
        f"    of which cache reads           {total_cache:>10,} "
        f"({total_cache / total_ctx * 100:.1f}%)"
    )
    print(
        f"    total output                   "
        f"{sum(t.output_tokens for t in all_turns):>10,}"
    )

    # Growth: does context climb through a session?
    first = contexts[: max(1, len(contexts) // 10)]
    last = contexts[-max(1, len(contexts) // 10) :]
    print()
    print(f"    mean context, first decile     {statistics.mean(first):>10,.0f}")
    print(f"    mean context, last decile      {statistics.mean(last):>10,.0f}")

    print()
    print("  MOST-REPEATEDLY-READ FILES (question 8)")
    print(f"{'reads':>7}  path")
    repeated = [(n, p) for p, n in reads.items() if n > 1]
    repeated.sort(reverse=True)
    for count, read_path in repeated[:20]:
        print(f"{count:>7}  {read_path}")
    print()
    print(f"  distinct files read              {len(reads):,}")
    print(f"  files read more than once        {len(repeated):,}")
    print(f"  total read operations            {sum(reads.values()):,}")

    print()
    print("  COMMAND VERBS")
    for verb, count in verbs.most_common(10):
        print(f"{count:>7}  {verb}")

    result = {
        "scope": (
            "sessions present on this machine only; does not generalise to "
            "other machines or users"
        ),
        "transcripts": len(files),
        "assistant_turns": len(all_turns),
        "tool_results": results,
        "context_tokens_per_turn": {
            "median": round(statistics.median(contexts)),
            "mean": round(statistics.mean(contexts)),
            "p90": round(statistics.quantiles(contexts, n=10)[8]),
            "max": max(contexts),
            "min": min(contexts),
        },
        "totals": {
            "context_processed": total_ctx,
            "cache_reads": total_cache,
            "cache_read_share": round(total_cache / total_ctx, 4),
            "output": sum(t.output_tokens for t in all_turns),
        },
        "growth": {
            "mean_first_decile": round(statistics.mean(first)),
            "mean_last_decile": round(statistics.mean(last)),
        },
        "reads": {
            "distinct_files": len(reads),
            "files_read_more_than_once": len(repeated),
            "total_read_operations": sum(reads.values()),
            "most_repeated": [{"path": p, "reads": n} for n, p in repeated[:40]],
        },
        "command_verbs": dict(verbs.most_common(20)),
    }
    out_path = OUT / "context.json"
    out_path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
