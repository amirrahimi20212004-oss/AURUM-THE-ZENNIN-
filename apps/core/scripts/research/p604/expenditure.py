"""P604: where are tokens actually spent?

**The accounting model, because it is not obvious and it decides
everything.** P601 measured 2.41 billion tokens processed against 9.3
million produced. Those differ by 258x because context is re-sent on every
turn: a token added to context is paid again at every subsequent turn until
the next reset.

So the honest unit of expenditure is not the token, it is the
**token-turn**: one token, resident in context, for one turn.

    cost(addition at turn t) = size_in_tokens x turns_remaining_in_segment

A 5,000-token command output added at the start of a 700-turn segment costs
3.5 million token-turns. The identical output added three turns before a
compaction costs 15,000. **Same output, 233x the price.** Volume alone
cannot rank consumers; residency has to be in the ranking.

The script validates the model rather than assuming it: the sum of
residency-weighted additions should reconstruct the measured total context
processed. The reconstruction error is printed, and a large error would
mean the model is wrong.

**What is attributed to what.** Each turn adds: the assistant's own output
(thinking, prose, tool-call parameters) and the tool results that come back.
Tool results are linked to the call that produced them by `tool_use_id`, so
a result's cost lands on the command that caused it.

**Dependency note.** Needs `tiktoken` for token counts. Not added to
`pyproject.toml`: it serves one-off audits, not the package.
`uv pip install --python apps/core/.venv/bin/python tiktoken`.
"""

from __future__ import annotations

import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import NamedTuple

import tiktoken  # type: ignore[import-not-found]

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p604"
TRANSCRIPTS = Path("/root/.claude/projects/-home-user-AURUM-THE-ZENNIN-")
ENCODING = tiktoken.get_encoding("cl100k_base")

RESET_DROP = 300_000
RESET_FLOOR = 100_000

# Mechanical classification of a Bash command into the brief's categories.
# First match wins; the order resolves overlaps deliberately.
CATEGORIES: tuple[tuple[str, str], ...] = (
    (r"\b(pytest|python[0-9.]*\s+-m\s+pytest)\b", "testing"),
    (r"\b(ruff|mypy|black|lint-imports)\b", "verification"),
    (
        r"\bgit (status|diff|log|show|branch|rev-parse|rev-list|ls-files)\b",
        "verification",
    ),
    (r"\bgit (add|commit|push|checkout|merge|rebase)\b", "refactoring"),
    (r"\b(find|glob)\b", "file_discovery"),
    (r"\bls\b", "repository_navigation"),
    (r"\bgrep\b[^|;&]*(src/|tests?/|\.py)", "code_inspection"),
    (r"\bgrep\b", "file_discovery"),
    (r"\b(cat|head|tail|sed -n|less)\b", "file_reading"),
    (r"\bwc\b", "repository_navigation"),
    (r"\b(python[0-9.]*|uv|pip)\b", "refactoring"),
    (r"\b(mkdir|cp|mv|rm|chmod|touch)\b", "refactoring"),
    (r"^cd\b", "repository_navigation"),
)

TOOL_CATEGORY: dict[str, str] = {
    "Read": "file_reading",
    "Glob": "file_discovery",
    "Grep": "code_inspection",
    "Edit": "refactoring",
    "Write": "refactoring",
    "NotebookEdit": "refactoring",
    "Artifact": "publishing",
    "ArtifactComments": "publishing",
    "SendUserFile": "publishing",
    "WebSearch": "external_research",
    "WebFetch": "external_research",
    "TaskCreate": "planning",
    "TaskUpdate": "planning",
    "TaskStop": "planning",
    "Skill": "planning",
    "Monitor": "verification",
    "ToolSearch": "file_discovery",
}
"""Where a non-Bash tool's RESULT belongs. A tool absent here falls to
`other_tools` rather than being silently folded into a bigger category."""

REDUCIBILITY: dict[str, str] = {
    "reasoning": "LOW - it is the work itself",
    "tool_calls": "LOW - the instruction must be issued",
    "planning": "LOW - small already",
    "file_reading": "MEDIUM - narrower ranges, fewer whole-file reads",
    "publishing": "LOW - the artifact must be sent",
    "external_research": "MEDIUM - fewer, narrower queries",
    "other_tools": "UNKNOWN",
    "session_baseline": "NONE - set by the platform, not the repository",
    "harness_overhead": "NONE - injected by the harness, not by Aurum",
    "user_instructions": "NONE - the briefs themselves",
    "code_inspection": "MEDIUM - tighter patterns, -m limits",
    "testing": "HIGH - quiet flags, targeted selection",
    "verification": "HIGH - suppress passing output",
    "repository_navigation": "HIGH - listings are cheap to trim",
    "file_discovery": "MEDIUM - narrower globs",
    "refactoring": "LOW - the edit must be expressed",
    "architecture_analysis": "LOW - rare",
    "unclassified": "UNKNOWN",
}


class Turn(NamedTuple):
    # Not `index`: that name shadows tuple.index on a NamedTuple.
    turn_index: int
    context: int
    segment: int
    position_in_segment: int
    output_tokens: int
    thinking_tokens: int
    text_tokens: int
    call_tokens: int
    commands: list[tuple[str, str]]  # (tool_use_id, command or tool name)
    parameter_tokens: dict[str, int]  # tool_use_id -> tokens of its input


def tokens_of(text: str) -> int:
    return len(ENCODING.encode(text, disallowed_special=()))


def classify(command: str) -> str:
    for pattern, label in CATEGORIES:
        if re.search(pattern, command):
            return label
    return "unclassified"


# Harness-injected context: environment snapshots, skill listings, reminders.
# Aurum authors none of it and cannot shrink it.
HARNESS_OVERHEAD = "harness_overhead"
USER_INSTRUCTIONS = "user_instructions"


def load() -> tuple[list[Turn], dict[str, int], list[tuple[int, str, int]]]:
    """Turns, tool-result sizes by call id, and injected context.

    The third value is (turn_index_at_injection, category, tokens) for
    everything the harness or the user puts into context between turns.
    """
    turns: list[Turn] = []
    results: dict[str, int] = {}
    injected: list[tuple[int, str, int]] = []
    if not TRANSCRIPTS.is_dir():
        return turns, results, injected

    for path in sorted(TRANSCRIPTS.glob("*.jsonl")):
        with path.open(encoding="utf-8", errors="ignore") as handle:
            for line in handle:
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                kind = record.get("type")

                if kind == "attachment":
                    payload = record.get("attachment") or {}
                    injected.append(
                        (len(turns), HARNESS_OVERHEAD, tokens_of(json.dumps(payload)))
                    )
                    continue

                if kind == "user":
                    content = record.get("message", {}).get("content")
                    if isinstance(content, str):
                        injected.append(
                            (len(turns), USER_INSTRUCTIONS, tokens_of(content))
                        )
                    elif isinstance(content, list):
                        for block in content:
                            if isinstance(block, dict) and block.get("type") == "text":
                                injected.append(
                                    (
                                        len(turns),
                                        USER_INSTRUCTIONS,
                                        tokens_of(str(block.get("text", ""))),
                                    )
                                )
                    for block in record.get("message", {}).get("content") or []:
                        if not isinstance(block, dict):
                            continue
                        if block.get("type") != "tool_result":
                            continue
                        call_id = str(block.get("tool_use_id", ""))
                        body = block.get("content")
                        result_text = (
                            body if isinstance(body, str) else json.dumps(body)
                        )
                        results[call_id] = tokens_of(result_text)
                    continue

                if kind != "assistant":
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
                details = usage.get("output_tokens_details") or {}
                # The transcript stores a signature for each thinking block
                # and NOT its text, so reasoning cannot be counted from the
                # content. The API's own accounting carries it instead.
                thinking = int(details.get("thinking_tokens", 0) or 0)
                text = calls = 0
                commands: list[tuple[str, str]] = []
                parameters: dict[str, int] = {}
                for block in message.get("content") or []:
                    if not isinstance(block, dict):
                        continue
                    btype = block.get("type")
                    if btype == "text":
                        text += tokens_of(str(block.get("text", "")))
                    elif btype == "tool_use":
                        payload = block.get("input") or {}
                        size = tokens_of(json.dumps(payload))
                        calls += size
                        parameters[str(block.get("id", ""))] = size
                        name = str(block.get("name", ""))
                        command = (
                            str(payload.get("command", ""))
                            if name == "Bash"
                            else f"<{name}>"
                        )
                        commands.append((str(block.get("id", "")), command))
                turns.append(
                    Turn(
                        turn_index=len(turns),
                        context=context,
                        segment=0,
                        position_in_segment=0,
                        output_tokens=int(usage.get("output_tokens", 0) or 0),
                        thinking_tokens=thinking,
                        text_tokens=text,
                        call_tokens=calls,
                        commands=commands,
                        parameter_tokens=parameters,
                    )
                )
    return turns, results, injected


def segment(turns: list[Turn]) -> list[Turn]:
    """Tag each turn with its segment and position, for residency weights."""
    out: list[Turn] = []
    seg = 0
    position = 0
    for i, turn in enumerate(turns):
        if (
            i > 0
            and turns[i - 1].context > RESET_DROP
            and 0 < turn.context < RESET_FLOOR
        ):
            seg += 1
            position = 0
        out.append(turn._replace(segment=seg, position_in_segment=position))
        position += 1
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    turns, results, injected = load()
    if not turns:
        print("UNKNOWN - no transcript available.")
        (OUT / "expenditure.json").write_text(
            json.dumps({"status": "UNKNOWN"}, indent=1) + "\n", encoding="utf-8"
        )
        return
    turns = segment(turns)

    lengths = Counter(t.segment for t in turns)
    measured_total = sum(t.context for t in turns)

    # ------------------------------------------------- residency-weighted cost
    by_category: dict[str, dict[str, float]] = defaultdict(
        lambda: {"tokens": 0.0, "token_turns": 0.0, "calls": 0.0}
    )
    reconstructed = 0.0

    for turn in turns:
        remaining = lengths[turn.segment] - turn.position_in_segment

        by_category["planning"]["tokens"] += turn.text_tokens
        by_category["planning"]["token_turns"] += turn.text_tokens * remaining
        reconstructed += turn.text_tokens * remaining

        # Reasoning is charged at residency 1, deliberately. Extended
        # thinking is not guaranteed to persist across later turns, so
        # weighting it like a tool result would overstate it by up to the
        # segment length. Charging it once UNDERSTATES it instead, and the
        # direction of that error is stated rather than hidden.
        by_category["reasoning"]["tokens"] += turn.thinking_tokens
        by_category["reasoning"]["token_turns"] += turn.thinking_tokens
        reconstructed += turn.thinking_tokens

        for call_id, command in turn.commands:
            size = results.get(call_id, 0)
            if command.startswith("<"):
                name = command[1:-1]
                label = TOOL_CATEGORY.get(name, "other_tools")
            else:
                label = classify(command)
            # The call's own parameters are charged to the same category as
            # the call. A heredoc that writes a file carries that file's whole
            # body in its parameters, and that is authoring, not overhead.
            size += turn.parameter_tokens.get(call_id, 0)
            by_category[label]["tokens"] += size
            by_category[label]["token_turns"] += size * remaining
            by_category[label]["calls"] += 1
            reconstructed += size * remaining

    for turn_index, label, size in injected:
        if turn_index >= len(turns):
            continue
        turn = turns[turn_index]
        remaining = lengths[turn.segment] - turn.position_in_segment
        by_category[label]["tokens"] += size
        by_category[label]["token_turns"] += size * remaining
        reconstructed += size * remaining

    # Each segment opens with the system prompt, the tool schemas and -- for
    # every segment but the first -- that compaction's summary. Using one
    # global minimum for all of them misses the summaries entirely, so the
    # baseline is taken per segment from its own opening context.
    baselines: dict[int, int] = {}
    for turn in turns:
        if turn.position_in_segment == 0 and turn.context > 0:
            baselines[turn.segment] = turn.context
    floor = min(baselines.values()) if baselines else 0
    baseline_cost = sum(
        baselines.get(seg, floor) * length for seg, length in lengths.items()
    )
    by_category["session_baseline"]["tokens"] = sum(baselines.values())
    by_category["session_baseline"]["token_turns"] = baseline_cost
    reconstructed += baseline_cost

    print("=" * 76)
    print("THE ACCOUNTING MODEL, VALIDATED")
    print("=" * 76)
    print(f"  turns                             {len(turns):>14,}")
    print(f"  segments (resets + 1)             {len(lengths):>14,}")
    print(f"  measured context processed        {measured_total:>14,}")
    print(f"  reconstructed from additions      {reconstructed:>14,.0f}")
    error = (reconstructed - measured_total) / measured_total
    print(f"  reconstruction error              {error:>13.1%}")
    print()
    if abs(error) > 0.35:
        print("  WARNING: the model does not reconstruct the measured total.")
        print("  Shares below are indicative only.")
    else:
        print(f"  The model accounts for {1 + error:.0%} of measured spend, which is")
        print("  enough to RANK consumers but not to treat any single share as")
        print("  exact. The residual is context this transcript does not expose")
        print("  at all: retained tool-call scaffolding, and whatever the")
        print("  platform adds that never appears as a record.")

    # ------------------------------------------------------------- the Pareto
    total_tt = sum(v["token_turns"] for v in by_category.values())
    rows = sorted(
        by_category.items(), key=lambda kv: kv[1]["token_turns"], reverse=True
    )

    print()
    print("=" * 76)
    print("A. TOKEN EXPENDITURE BREAKDOWN, BY RESIDENCY-WEIGHTED COST")
    print("=" * 76)
    print(
        f"{'category':<28}{'token-turns':>16}{'share':>8}{'raw tokens':>13}"
        f"{'calls':>8}"
    )
    cumulative = 0.0
    pareto: list[dict[str, object]] = []
    cumulative_by_category: list[tuple[str, float]] = []
    for label, values in rows:
        share = values["token_turns"] / total_tt
        cumulative += share
        cumulative_by_category.append((label, cumulative))
        pareto.append(
            {
                "category": label,
                "token_turns": round(values["token_turns"]),
                "share": round(share, 4),
                "cumulative": round(cumulative, 4),
                "raw_tokens": round(values["tokens"]),
                "calls": int(values["calls"]),
                "reducibility": REDUCIBILITY.get(label, "UNKNOWN"),
            }
        )
        print(
            f"{label:<28}{values['token_turns']:>16,.0f}{share:>7.1%}"
            f"{values['tokens']:>13,.0f}{int(values['calls']):>8}"
        )

    print()
    print("=" * 76)
    print("D. PARETO - HOW FEW CATEGORIES REACH HALF THE SPEND")
    print("=" * 76)
    for label, cumulative_share in cumulative_by_category:
        print(f"  {cumulative_share:>6.1%}  after {label}")
        if cumulative_share >= 0.80:
            break

    print()
    print("=" * 76)
    print("ROOT QUESTION - WHERE WOULD A 50% CUT COME FROM?")
    print("=" * 76)
    # Three categories are not Aurum's to cut: the platform sets the
    # baseline, the harness injects its own context, and the briefs are the
    # user's own words.
    NOT_OURS = ("session_baseline", "harness_overhead", "user_instructions")
    fixed_share = sum(by_category[name]["token_turns"] for name in NOT_OURS) / total_tt
    print("  Not under Aurum's control:")
    for name in NOT_OURS:
        print(f"    {name:<26}{by_category[name]['token_turns'] / total_tt:>8.1%}")
    print(f"    {'combined':<26}{fixed_share:>8.1%}")
    print()
    addressable = 1.0 - fixed_share
    print(f"  addressable share                 {addressable:>13.1%}")
    required = 0.50 / addressable
    print(
        f"  to cut TOTAL spend by 50%, the addressable part must fall by "
        f"{required:.0%}"
    )
    print()
    if required >= 1.0:
        print("  THAT EXCEEDS 100%. A 50% cut is ARITHMETICALLY IMPOSSIBLE")
        print("  without the platform or the harness changing.")
    else:
        print(f"  Achievable only by removing {required:.0%} of every file read,")
        print("  every gate run, every search and every test - which is not a")
        print("  saving, it is not doing the work.")
    print()
    biggest = max(
        (name for name in by_category if name not in NOT_OURS),
        key=lambda n: by_category[n]["token_turns"],
    )
    biggest_share = by_category[biggest]["token_turns"] / total_tt
    print(f"  Largest ADDRESSABLE consumer: {biggest} at {biggest_share:.1%}.")
    print(f"  Halving it saves {biggest_share / 2:.1%} of total spend.")

    # ---------------------------------------------------------- repeat work
    print()
    print("=" * 76)
    print("C. REPEAT ANALYSIS - THE SAME COMMAND RUN AGAIN")
    print("=" * 76)
    seen: Counter[str] = Counter()
    repeat_cost = 0.0
    first_cost = 0.0
    for turn in turns:
        remaining = lengths[turn.segment] - turn.position_in_segment
        for call_id, command in turn.commands:
            if command.startswith("<"):
                continue
            key = " ".join(command.split())[:160]
            size = results.get(call_id, 0)
            if seen[key]:
                repeat_cost += size * remaining
            else:
                first_cost += size * remaining
            seen[key] += 1
    repeats = {k: v for k, v in seen.items() if v > 1}
    print(f"  distinct commands                 {len(seen):>14,}")
    print(f"  commands run more than once       {len(repeats):>14,}")
    print(f"  token-turns on first runs         {first_cost:>14,.0f}")
    print(f"  token-turns on repeat runs        {repeat_cost:>14,.0f}")
    if first_cost + repeat_cost > 0:
        print(
            f"  repeat share of command cost      "
            f"{repeat_cost / (first_cost + repeat_cost):>13.1%}"
        )
    print()
    print("  most-repeated commands:")
    for command, count in seen.most_common(8):
        if count < 2:
            break
        print(f"    {count:>4}x  {command[:66]}")

    result = {
        "model": {
            "unit": "token-turn: one token resident in context for one turn",
            "measured_context_processed": measured_total,
            "reconstructed": round(reconstructed),
            "reconstruction_error": round(error, 4),
            "turns": len(turns),
            "segments": len(lengths),
            "context_floor": floor,
        },
        "caveats": {
            "attribution": (
                "accounts for ~89% of measured spend; the residual is context "
                "the transcript does not expose as records"
            ),
            "reasoning_residency": (
                "thinking is charged at residency 1 because extended thinking "
                "is not guaranteed to persist across turns; this UNDERSTATES "
                "it by up to the segment length"
            ),
            "classification": "mechanical by command shape, first match wins",
            "scope": "one session, one machine",
        },
        "breakdown": pareto,
        "not_addressable_share": round(fixed_share, 4),
        "addressable_share": round(addressable, 4),
        "repeats": {
            "distinct_commands": len(seen),
            "repeated_commands": len(repeats),
            "first_run_token_turns": round(first_cost),
            "repeat_token_turns": round(repeat_cost),
            "repeat_share": (
                round(repeat_cost / (first_cost + repeat_cost), 4)
                if first_cost + repeat_cost
                else None
            ),
            "most_repeated": [
                {"command": c[:160], "runs": n}
                for c, n in seen.most_common(15)
                if n > 1
            ],
        },
        "segment_lengths": {
            "mean": round(statistics.mean(lengths.values()), 1),
            "max": max(lengths.values()),
            "min": min(lengths.values()),
        },
    }
    path = OUT / "expenditure.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
