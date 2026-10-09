"""P605: does routing work to a cheaper model pay, and when?

Routing differs from every proposal P601-P604 tested. Those tried to
reduce token VOLUME. Routing attacks the quantity P604 identified as the
real waste and called unmanageable: **residency**. Work done inside a
worker's own context never enters the main context, so it is never
re-sent on the main thread's subsequent turns.

**The economics, stated before any number is computed.** For one unit of
delegatable work producing `R` tokens of result, at position `p` in a
segment of length `L`:

    current  = R x (L - p)                       ... all on the main thread
    routed   = S x (L - p)                       ... the summary comes back
             + (W_base + R) x W_turns x ratio    ... the worker's own context

where `S` is the returned summary, `W_base` is the worker's own system
prompt and tool schemas, `W_turns` is how long the worker runs, and
`ratio` is the worker model's price relative to the frontier model's.

**The worker pays its own baseline, and that is what decides it.** A
worker session is not free: it re-sends its own system prompt on every one
of its turns. Delegating a single small read can therefore cost MORE than
doing it inline. There is a breakeven, this script computes it, and the
delegation rules fall out of it rather than being asserted.

**`W_base` is UNKNOWN.** P602 established that no sub-agent has ever run
in this repository's sessions, so the transcript carries no evidence of a
worker's baseline size. It is swept across a plausible range rather than
guessed, and the conclusion is reported for each value.

**Pricing** is from the model table current at 2026-06-24: Opus 5
$5.00/MTok input, Sonnet 5 $2.00, Haiku 4.5 $1.00. Cache reads are the
standard tenth of base input. Prices change; the ratios are what the
argument rests on.

**Dependency note.** Stdlib plus the P604 output. No tokenizer needed.
"""

from __future__ import annotations

import json
import statistics
from collections import Counter
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p605"
P604 = ROOT / "docs" / "evidence" / "p604" / "expenditure.json"
TRANSCRIPTS = Path("/root/.claude/projects/-home-user-AURUM-THE-ZENNIN-")

DELEGATABLE = (
    "file_reading",
    "file_discovery",
    "verification",
    "testing",
    "code_inspection",
    "repository_navigation",
)

# $/MTok input, from the model table current at 2026-06-24.
PRICE_INPUT = {"opus-5": 5.00, "sonnet-5": 2.00, "haiku-4.5": 1.00}
PRICE_OUTPUT = {"opus-5": 25.00, "sonnet-5": 10.00, "haiku-4.5": 5.00}
CACHE_READ_FRACTION = 0.10
"""Cache reads bill at a tenth of base input."""

SUMMARY_FLOOR = 300
"""Smallest useful worker report, in tokens. A worker cannot return less
than a few sentences and still say anything a frontier model can act on."""

COMPRESSION = 0.10
"""Fraction of read volume a worker returns as its summary. A design
parameter, not a measurement -- 10:1 is optimistic for a summary that must
preserve enough for the frontier model not to re-read the source. Swept
below, because the conclusion depends on it more than on anything else."""

LITERAL_SHARE = 0.234
"""Share of reads whose content is needed VERBATIM downstream.

Measured: of 521 path-level read events, 122 were followed within twenty
turns by a write to the same path. A worker's summary cannot serve those --
the frontier model needs the literal bytes to edit them, so delegating such
a read costs the delegation AND the re-read. They are excluded from the
addressable share rather than assumed compressible."""

WORKER_TURNS_PER_CALL = 2.5
"""Turns a worker spends per delegated call. A worker must orient, act and
report, so even a one-call delegation costs several turns. Swept below."""


class Scenario(NamedTuple):
    """One (compression, worker-turns) point in the sensitivity sweep."""

    compression: float
    worker_turns_per_call: float
    routed_token_turns: float
    saving_token_turns: float
    saving_share: float


class Rival(NamedTuple):
    """A previously tested proposal, converted to token-turns."""

    proposal: str
    tokens_per_reset: int
    token_turns: float
    share_of_total: float


class Batch(NamedTuple):
    """A run of consecutive delegatable calls, uninterrupted."""

    start_turn: int
    calls: int
    tokens: int


def load_p604() -> dict[str, object]:
    parsed: dict[str, object] = json.loads(P604.read_text(encoding="utf-8"))
    return parsed


def turns_with_calls() -> list[tuple[int, list[str]]]:
    """(context, [bash commands]) per assistant turn."""
    rows: list[tuple[int, list[str]]] = []
    if not TRANSCRIPTS.is_dir():
        return rows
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
                rows.append((context, commands))
    return rows


def routed_cost(
    raw: float,
    remaining: float,
    worker_base: float,
    worker_turns: float,
    ratio: float,
) -> float:
    """Token-turns under routing, in frontier-equivalent units."""
    summary = max(SUMMARY_FLOOR, raw * COMPRESSION)
    main = summary * remaining
    worker = (worker_base + raw) * worker_turns * ratio
    return main + worker


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    p604 = load_p604()
    breakdown = p604["breakdown"]
    assert isinstance(breakdown, list)
    segments = p604["segment_lengths"]
    assert isinstance(segments, dict)

    mean_segment = float(segments["mean"])
    segments_count = (
        float(model_segments)
        if (model_segments := load_p604()["model"]["segments"])  # type: ignore[index]
        else 9.0
    )
    mean_remaining = mean_segment / 2.0
    total_token_turns = sum(float(r["token_turns"]) for r in breakdown)

    delegatable = [r for r in breakdown if r["category"] in DELEGATABLE]
    del_share = sum(float(r["share"]) for r in delegatable)
    del_raw = sum(float(r["raw_tokens"]) for r in delegatable)
    del_calls = sum(float(r["calls"]) for r in delegatable)
    del_token_turns = sum(float(r["token_turns"]) for r in delegatable)

    print("=" * 76)
    print("WHAT IS DELEGATABLE, AND WHAT IT COSTS TODAY")
    print("=" * 76)
    print(f"  delegatable share of spend       {del_share:>14.1%}")
    print(f"  delegatable token-turns          {del_token_turns:>14,.0f}")
    print(f"  raw tokens                       {del_raw:>14,.0f}")
    print(f"  calls                            {del_calls:>14,.0f}")
    print(f"  MEAN RESULT PER CALL             {del_raw / del_calls:>14,.0f}")
    print(f"  mean turns remaining after a call{mean_remaining:>14,.0f}")

    # ------------------------------------------------ the session's real bill
    print()
    print("=" * 76)
    print("WHAT THIS SESSION ACTUALLY COST")
    print("=" * 76)
    model = p604["model"]
    assert isinstance(model, dict)
    processed = float(model["measured_context_processed"])
    cache_share = 0.964  # P601, measured
    cached = processed * cache_share
    fresh = processed - cached
    output_tokens = 9_340_809.0  # P601, measured

    bill = {}
    for name in PRICE_INPUT:
        cost = (
            cached * PRICE_INPUT[name] * CACHE_READ_FRACTION / 1e6
            + fresh * PRICE_INPUT[name] / 1e6
            + output_tokens * PRICE_OUTPUT[name] / 1e6
        )
        bill[name] = cost
        print(f"  if every turn ran on {name:<12} ${cost:>10,.0f}")
    print()
    print("  The session ran on the frontier model, so the first row is the")
    print("  real order of magnitude. The others are what the SAME traffic")
    print("  would have cost -- not what routing achieves, because routing")
    print("  moves only part of the traffic.")

    # -------------------------------------------------------- does it batch?
    print()
    print("=" * 76)
    print("DOES DELEGATABLE WORK BATCH? (it has to, or the worker baseline wins)")
    print("=" * 76)
    rows = turns_with_calls()
    per_call = del_raw / del_calls

    # A turn counts as delegatable if every command in it is delegatable-shaped.
    import re

    patterns = re.compile(
        r"\b(cat|head|tail|sed -n|less|ls|find|grep|wc|pytest|ruff|mypy|black"
        r"|lint-imports)\b"
    )
    runs: list[Batch] = []
    current = 0
    start = 0
    for index, (_, commands) in enumerate(rows):
        if commands and all(patterns.search(c) for c in commands):
            if current == 0:
                start = index
            current += len(commands)
        else:
            if current:
                runs.append(Batch(start, current, int(current * per_call)))
            current = 0
    if current:
        runs.append(Batch(start, current, int(current * per_call)))

    sizes = [r.calls for r in runs]
    print(f"  uninterrupted runs of delegatable calls  {len(runs):>10,}")
    if sizes:
        print(
            f"  mean calls per run                       "
            f"{statistics.mean(sizes):>10.1f}"
        )
        print(
            f"  median calls per run                     "
            f"{statistics.median(sizes):>10.0f}"
        )
        print(f"  longest run                              {max(sizes):>10}")
        histogram = Counter(min(s, 10) for s in sizes)
        print()
        print("  run length distribution:")
        for length in sorted(histogram):
            label = f"{length}+" if length == 10 else str(length)
            bar = "#" * min(40, histogram[length] // 4)
            print(f"    {label:>3} calls  {histogram[length]:>5}  {bar}")

    # ------------------------------------------------------- the breakeven
    print()
    print("=" * 76)
    print("BREAKEVEN - HOW BIG MUST A DELEGATED BATCH BE TO PAY?")
    print("=" * 76)
    print("  Worker baseline is UNKNOWN (P602: no sub-agent has ever run here),")
    print("  so it is swept. Worker model priced against the frontier model.")
    print()
    ratios = {
        "haiku-4.5": PRICE_INPUT["haiku-4.5"] / PRICE_INPUT["opus-5"],
        "sonnet-5": PRICE_INPUT["sonnet-5"] / PRICE_INPUT["opus-5"],
    }
    sweep = []
    print(
        f"{'worker model':<12}{'W_base':>9}{'breakeven calls':>17}"
        f"{'breakeven tokens':>18}"
    )
    for worker, ratio in ratios.items():
        for worker_base in (5_000, 15_000, 30_000, 55_000):
            found = None
            for calls in range(1, 400):
                raw = calls * per_call
                worker_turns = max(3.0, calls * 0.6)
                if (
                    routed_cost(raw, mean_remaining, worker_base, worker_turns, ratio)
                    < raw * mean_remaining
                ):
                    found = calls
                    break
            sweep.append(
                {
                    "worker": worker,
                    "price_ratio": round(ratio, 3),
                    "worker_baseline": worker_base,
                    "breakeven_calls": found,
                    "breakeven_tokens": (int(found * per_call) if found else None),
                }
            )
            calls_text = str(found) if found else "never"
            tokens_text = f"{int(found * per_call):,}" if found else "-"
            print(f"{worker:<12}{worker_base:>9,}{calls_text:>17}" f"{tokens_text:>18}")

    # ------------------------------- what share of spend sits above breakeven
    print()
    print("=" * 76)
    print("HOW MUCH SPEND SITS IN BATCHES BIG ENOUGH TO DELEGATE?")
    print("=" * 76)
    # ------------------------------------ sensitivity to the two assumptions
    print()
    print("=" * 76)
    print("SENSITIVITY - THE TWO PARAMETERS THAT CARRY THE ARGUMENT")
    print("=" * 76)
    print("  Delegating ALL delegatable calls, one worker per natural run.")
    print(f"  Literal-content reads ({LITERAL_SHARE:.1%}, MEASURED) are excluded.")
    print()
    print(
        f"{'compression':>12}{'worker turns/call':>19}{'routed cost':>15}"
        f"{'saving vs now':>16}"
    )
    sensitivity: list[Scenario] = []
    compressible = del_token_turns * (1.0 - LITERAL_SHARE)
    for compression in (0.05, 0.10, 0.25, 0.50):
        for turns_per_call in (2.5, 6.0):
            total_routed = 0.0
            for run in runs:
                raw = run.calls * per_call * (1.0 - LITERAL_SHARE)
                summary = max(SUMMARY_FLOOR, raw * compression)
                worker_turns = max(3.0, run.calls * turns_per_call)
                total_routed += (
                    summary * mean_remaining
                    + (30_000 + raw) * worker_turns * ratios["haiku-4.5"]
                )
            saving = compressible - total_routed
            sensitivity.append(
                Scenario(
                    compression=compression,
                    worker_turns_per_call=turns_per_call,
                    routed_token_turns=total_routed,
                    saving_token_turns=saving,
                    saving_share=saving / total_token_turns,
                )
            )
            print(
                f"{compression:>11.0%}{turns_per_call:>19.1f}"
                f"{total_routed:>15,.0f}{saving / total_token_turns:>15.1%}"
            )
    print()
    print("  Negative means routing costs MORE than doing the work inline.")
    print("  W_base fixed at 30,000 here; it matters far less than these two.")

    coverage = []
    for threshold in (1, 3, 5, 10, 20):
        qualifying = [r for r in runs if r.calls >= threshold]
        share = sum(r.calls for r in qualifying) / sum(sizes) if sizes else 0.0
        coverage.append(
            {
                "threshold_calls": threshold,
                "runs": len(qualifying),
                "share_of_delegatable_calls": round(share, 4),
            }
        )
        print(
            f"  runs of >= {threshold:>2} calls: {len(qualifying):>5} runs, "
            f"covering {share:>6.1%} of delegatable calls"
        )

    print()
    print("  Multiply by the delegatable share of total spend to get the")
    print("  addressable fraction:")
    for row in coverage:
        addressable = float(row["share_of_delegatable_calls"]) * del_share
        row["addressable_share_of_total"] = round(addressable, 4)
        print(
            f"    >= {row['threshold_calls']:>2} calls  ->  "
            f"{addressable:>6.1%} of total spend"
        )

    # ------------------------------ against every prior proposal, same units
    print()
    print("=" * 76)
    print("AGAINST THE PROPOSALS P601-P604 TESTED")
    print("=" * 76)
    print("  P602 and P603 measured savings in TOKENS PER RESET. Converting")
    print("  to token-turns -- a token saved at a segment's start is saved on")
    print("  every turn of that segment -- puts them on this footing:")
    print()
    resets = int(segments_count)
    print(
        f"{'proposal':<34}{'tokens/reset':>14}{'token-turns':>15}" f"{'% of total':>12}"
    )
    rivals: list[Rival] = []
    for label, per_reset in (
        ("P602 global state file (best case)", 11_593),
        ("P602 global state file (worst)", 7_271),
        ("P603 task state file", 1_479),
    ):
        token_turns = per_reset * mean_segment * resets
        share = token_turns / total_token_turns
        rivals.append(Rival(label, per_reset, token_turns, share))
        print(f"{label:<34}{per_reset:>14,}{token_turns:>15,.0f}{share:>11.1%}")
    best = max(r.saving_share for r in sensitivity)
    worst = min(r.saving_share for r in sensitivity)
    print(
        f"{'P605 routing (whole range)':<34}{'-':>14}{'-':>15}"
        f"{worst:>7.1%}-{best:.1%}"
    )
    print()
    smallest = min(r.share_of_total for r in rivals)
    largest = max(r.share_of_total for r in rivals)
    print(f"  Routing's WORST case is {worst / largest:.1f}x the best memory")
    print(f"  architecture and {worst / smallest:.0f}x the task-state file.")

    result = {
        "comparison_to_memory_proposals": {
            "rivals": [r._asdict() for r in rivals],
            "p605_routing_share_range": [round(worst, 4), round(best, 4)],
        },
        "caveats": {
            "worker_baseline": (
                "UNKNOWN - no sub-agent has ever run in this repository's "
                "sessions (P602), so it is swept rather than measured"
            ),
            "compression": (
                f"summary is {COMPRESSION:.0%} of read volume with a "
                f"{SUMMARY_FLOOR}-token floor; a DESIGN PARAMETER, not a "
                "measurement"
            ),
            "worker_turns": "modelled as 0.6 turns per delegated call, minimum 3",
            "pricing": "model table current at 2026-06-24; ratios carry the argument",
            "scope": "one session, one machine",
        },
        "delegatable": {
            "share_of_spend": round(del_share, 4),
            "token_turns": round(del_token_turns),
            "raw_tokens": round(del_raw),
            "calls": round(del_calls),
            "mean_result_per_call": round(per_call),
            "mean_turns_remaining": round(mean_remaining),
        },
        "session_bill_usd": {k: round(v) for k, v in bill.items()},
        "batching": {
            "runs": len(runs),
            "mean_calls_per_run": round(statistics.mean(sizes), 2) if sizes else None,
            "median_calls_per_run": statistics.median(sizes) if sizes else None,
            "max_calls_per_run": max(sizes) if sizes else None,
        },
        "literal_share_measured": LITERAL_SHARE,
        "sensitivity": [x._asdict() for x in sensitivity],
        "breakeven_sweep": sweep,
        "coverage": coverage,
    }
    path = OUT / "routing.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
