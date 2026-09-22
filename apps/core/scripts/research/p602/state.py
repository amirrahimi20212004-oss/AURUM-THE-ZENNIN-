"""P602: generate CURRENT_AURUM_STATE.md -- the experiment's treatment.

This is the minimum implementation the experiment needs and nothing more.
It is NOT the memory layer P601 designed: there is no L2 findings file, no
L3 questions file, no YAML registry and no database. Those are only worth
building if the experiment says the idea works.

**Designed for utility, not completeness, and the design is measured.**
P602's `ceiling.py` classified what sessions actually do in the twelve
turns after a context reset. Only 19-29% of that work is GLOBAL -- the
kind a state file could answer -- and it is dominated by three things:
git state, where evidence lives, and gate status. Those three are what
this file carries. Everything else measured was task-local re-reading that
no global file can supply.

**Why it must be small.** The ceiling analysis puts the largest possible
saving at 7,924-12,246 tokens. Every token this file costs to read is
subtracted from that. P601 budgeted 4,584 tokens for a full memory index,
which would consume between 37% and 58% of the best case. This file
therefore targets a far smaller ceiling, and the build FAILS rather than
emitting a file that exceeds it.

**What is deliberately excluded**, each for a measured reason:

* Findings and open questions - P601 measured that no file maps to them;
  they would have to be hand-maintained, and `docs/Research/DECISIONS.md`
  is the repository's own evidence that hand-maintained state empties out.
* The campaign and decision registries - 2,724 of P601's 4,584 tokens for
  content the orientation split shows is consulted rarely. A path is
  carried instead so they can be read on demand.
* Anything task-local - by the measurement, this is 71-81% of post-reset
  work and is exactly what a global file cannot know.
"""

from __future__ import annotations

import json
import subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
MEMORY = ROOT / "docs" / "memory"
OUT = ROOT / "docs" / "evidence" / "p602"

CEILING_TOKENS = 1_500
"""Hard cap. The build fails above this rather than shipping a file whose
read cost eats the effect it is meant to produce. Enforced in characters
via CHARS_PER_TOKEN because the generator must not depend on a tokenizer."""

CHARS_PER_TOKEN = 3.57
"""Calibrated against a real tokenizer on this file's own output.

The corpus-wide ratio P601 measured is 4.07 chars/token, and using it here
under-reported this file by 12.3% (573 estimated against 653 actual) --
prose this dense tokenizes worse than the corpus average. Under-reporting
is the dangerous direction for a safety cap, so the ratio is set from the
observed error instead: 2,332 chars / 653 tokens = 3.57.

Keeping the generator tokenizer-free matters because it must run in any
container, including one where `tiktoken` is not installed."""


def git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()
    except subprocess.CalledProcessError:
        return "UNKNOWN"


def milestones(limit: int = 6) -> list[tuple[str, str]]:
    """Most recent evidence directories, newest first, with their titles."""
    evidence = ROOT / "docs" / "evidence"
    entries: list[tuple[float, str, str]] = []
    for directory in evidence.iterdir():
        if not directory.is_dir():
            continue
        headline = next(iter(sorted(directory.glob("00-*.md"))), None)
        if headline is None:
            continue
        first = headline.read_text(encoding="utf-8", errors="ignore").splitlines()
        title = first[0].lstrip("# ").strip() if first else directory.name
        entries.append((headline.stat().st_mtime, directory.name, title))
    entries.sort(reverse=True)
    return [(name, title) for _, name, title in entries[:limit]]


def render() -> str:
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    head = git("log", "-1", "--format=%h %ad %s", "--date=short")
    dirty = git("status", "--porcelain")
    recent = git("log", "-5", "--format=%h %ad %s", "--date=short")
    adr_dir = ROOT / "docs" / "adr"
    adrs = len(list(adr_dir.glob("adr-*.md"))) if adr_dir.is_dir() else 0

    lines = [
        "# Current Aurum State",
        "",
        f"Generated {date.today().isoformat()} by "
        "`apps/core/scripts/research/p602/state.py`. Do not edit by hand.",
        "",
        "## Mission",
        "",
        "Objective: a first funded-account payout.",
        "",
        "Bottleneck (P600, MEASURED): Aurum cannot distinguish "
        '"no edge exists in this data" from "the test is too weak to see '
        'one." Implied power of its own TSMOM test against the effect it '
        "sought is **0.155**.",
        "",
        "Next test (P600): plant a synthetic 2.0%/yr effect in the real "
        "series and measure how often the existing harness recovers it. "
        "Designed, not built.",
        "",
        "Standing constraint: market data comes from LSE. The key lives in "
        "`apps/core/.env` as `AURUM_MARKETDATA_LSE_API_KEY` and is never "
        "committed.",
        "",
        "## Repository",
        "",
        f"- branch: `{branch}`",
        f"- HEAD: {head}",
        f"- working tree: {'DIRTY' if dirty else 'clean'}",
        f"- ADRs: {adrs}",
        "",
        "Recent commits:",
        "",
        "```",
        recent,
        "```",
        "",
        "## Where things are",
        "",
        "- evidence: `docs/evidence/<milestone>/00-*.md`, raw output beside it",
        "- research scripts: `apps/core/scripts/research/<milestone>/`",
        "- decisions: `docs/adr/` (header table carries ID, Status, Date)",
        "- known data failures: `data_quality/known_failures.yaml`",
        "",
        "Recent milestones:",
        "",
    ]
    for name, title in milestones():
        lines.append(f"- `{name}` — {title}")
    lines += [
        "",
        "## Gates",
        "",
        "Run from `apps/core`: `ruff check .`, `black --check .`, "
        "`mypy --strict src`, `.venv/bin/lint-imports`, `pytest -q`.",
        "",
        "Postgres is not provisioned in ephemeral containers; DB-backed "
        "tests skip or fail collection. That is environmental, not a "
        "regression.",
        "",
        "## What this file is not",
        "",
        "It carries global orientation only. P602 measured that 71-81% of "
        "post-reset work is task-local re-reading, which no global file can "
        "supply. Read the milestone evidence document for anything specific.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    MEMORY.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    text = render()
    chars = len(text)
    estimate = round(chars / CHARS_PER_TOKEN)

    print(f"  characters                {chars:>8,}")
    print(
        f"  estimated tokens          {estimate:>8,}  (at {CHARS_PER_TOKEN} chars/token)"
    )
    print(f"  ceiling                   {CEILING_TOKENS:>8,}")

    status = "WITHIN" if estimate <= CEILING_TOKENS else "OVER"
    print(f"  verdict                   {status:>8}")

    result = {
        "characters": chars,
        "estimated_tokens": estimate,
        "ceiling": CEILING_TOKENS,
        "within_ceiling": estimate <= CEILING_TOKENS,
        "chars_per_token": CHARS_PER_TOKEN,
        "note": (
            "token figure is an estimate from a measured chars-per-token "
            "ratio, not a tokenizer"
        ),
    }
    (OUT / "state_build.json").write_text(
        json.dumps(result, indent=1) + "\n", encoding="utf-8"
    )

    if estimate > CEILING_TOKENS:
        print()
        print(
            f"  BUILD FAILS: {estimate - CEILING_TOKENS:,} tokens over the "
            "ceiling. A state file that costs more than it can save is "
            "worse than none."
        )
        return 1

    path = MEMORY / "CURRENT_AURUM_STATE.md"
    path.write_text(text + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
