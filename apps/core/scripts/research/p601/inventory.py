"""P601 A-C: what knowledge exists, where, and how much of it repeats.

Measures the repository rather than describing it. Nothing here is read
from recall; every figure is computed from the working tree or from git.

**Token counts are approximate and the direction of error is known.**
`tiktoken`'s `cl100k_base` is OpenAI's encoding, not Claude's. It is used
because it is a real tokenizer rather than a characters-divided-by-four
guess, but a Claude context figure derived from it carries an error of
roughly +/-10-20%. Every token figure this script prints is therefore an
ESTIMATE and is labelled one. Where a conclusion would flip inside that
band, the conclusion is reported as UNKNOWN instead.

**Duplication is measured by shingle overlap, not by similarity of
meaning.** Two documents that describe the same finding in different words
score as distinct here. The measurement therefore UNDERSTATES semantic
redundancy and is a lower bound.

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

SHINGLE = 9
"""Words per shingle. Long enough that ordinary English phrasing does not
collide by chance, short enough to catch a copied paragraph."""

NEAR_DUPLICATE = 0.30
"""Jaccard overlap above which two documents are reported as substantially
overlapping. Chosen before looking at the distribution and held."""


class Doc(NamedTuple):
    """One knowledge file, as measured."""

    path: str
    bytes_: int
    lines: int
    tokens: int
    last_commit: str
    days_since_commit: int
    commits: int
    inbound: int
    outbound: int


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout


def tokens_of(text: str) -> int:
    return len(ENCODING.encode(text, disallowed_special=()))


def knowledge_files() -> list[Path]:
    """Every tracked markdown file. Markdown is where prose knowledge lives;
    source and tests are measured separately because they are not narrative.
    """
    return [ROOT / line for line in git("ls-files", "*.md").splitlines() if line]


def link_graph(paths: list[Path]) -> tuple[dict[str, int], dict[str, int]]:
    """Inbound and outbound markdown link counts, resolved to real files.

    A document nothing links to and that links to nothing is a candidate
    orphan. This does not prove it is unused -- a human may open it
    directly -- so the result feeds a CANDIDATE column, never a verdict.
    """
    known = {p.relative_to(ROOT).as_posix() for p in paths}
    outbound: dict[str, int] = defaultdict(int)
    inbound: dict[str, int] = defaultdict(int)
    pattern = re.compile(r"\]\(([^)]+\.md)[^)]*\)")

    for path in paths:
        rel = path.relative_to(ROOT).as_posix()
        text = path.read_text(encoding="utf-8", errors="ignore")
        for target in pattern.findall(text):
            if target.startswith(("http://", "https://")):
                continue
            resolved = (path.parent / target).resolve()
            try:
                key = resolved.relative_to(ROOT).as_posix()
            except ValueError:
                continue
            if key in known:
                outbound[rel] += 1
                inbound[key] += 1
    return inbound, outbound


def shingles(text: str) -> set[int]:
    """Hashed word shingles, lowercased, punctuation stripped."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    if len(words) < SHINGLE:
        return set()
    return {
        hash(" ".join(words[i : i + SHINGLE])) for i in range(len(words) - SHINGLE + 1)
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    paths = knowledge_files()
    inbound, outbound = link_graph(paths)

    today = git("log", "-1", "--format=%ad", "--date=format:%Y-%m-%d").strip()
    docs: list[Doc] = []
    for path in paths:
        rel = path.relative_to(ROOT).as_posix()
        text = path.read_text(encoding="utf-8", errors="ignore")
        log = git("log", "--format=%ad", "--date=short", "--", rel).splitlines()
        last = log[0] if log else "UNKNOWN"
        if last != "UNKNOWN":
            days = (
                int(git("log", "-1", "--format=%ct", "--", rel).strip() or 0),
                int(git("log", "-1", "--format=%ct").strip()),
            )
            age = max(0, (days[1] - days[0]) // 86400)
        else:
            age = -1
        docs.append(
            Doc(
                path=rel,
                bytes_=len(text.encode("utf-8")),
                lines=len(text.splitlines()),
                tokens=tokens_of(text),
                last_commit=last,
                days_since_commit=age,
                commits=len(log),
                inbound=inbound.get(rel, 0),
                outbound=outbound.get(rel, 0),
            )
        )

    docs.sort(key=lambda d: d.tokens, reverse=True)
    total_tokens = sum(d.tokens for d in docs)
    total_bytes = sum(d.bytes_ for d in docs)

    print("=" * 76)
    print("A. CURRENT REPOSITORY STATE (measured)")
    print("=" * 76)
    print(f"  HEAD date                        {today}")
    print(f"  tracked markdown files           {len(docs)}")
    print(f"  markdown bytes                   {total_bytes:,}")
    print(f"  markdown tokens (cl100k, EST)    {total_tokens:,}")
    print(f"  chars per token (measured)       {total_bytes / total_tokens:.2f}")

    src = git("ls-files", "*.py").splitlines()
    src_bytes = sum((ROOT / p).stat().st_size for p in src if (ROOT / p).is_file())
    print(f"  tracked python files             {len(src)}")
    print(f"  python bytes                     {src_bytes:,}")

    print()
    print("=" * 76)
    print("B. KNOWLEDGE INVENTORY - 20 LARGEST DOCUMENTS BY TOKENS")
    print("=" * 76)
    print(f"{'tokens':>9}{'lines':>8}{'age d':>7}{'in':>5}{'out':>5}  path")
    for doc in docs[:20]:
        print(
            f"{doc.tokens:>9,}{doc.lines:>8}{doc.days_since_commit:>7}"
            f"{doc.inbound:>5}{doc.outbound:>5}  {doc.path}"
        )

    print()
    print("  by directory:")
    by_dir: dict[str, list[Doc]] = defaultdict(list)
    for doc in docs:
        parts = doc.path.split("/")
        key = "/".join(parts[:2]) if len(parts) > 1 else "(root)"
        by_dir[key].append(doc)
    print(f"{'tokens':>10}{'files':>7}{'share':>8}  directory")
    for key, group in sorted(
        by_dir.items(), key=lambda kv: sum(d.tokens for d in kv[1]), reverse=True
    )[:14]:
        tok = sum(d.tokens for d in group)
        print(f"{tok:>10,}{len(group):>7}{tok / total_tokens * 100:>7.1f}%  {key}")

    print()
    print("=" * 76)
    print("C. REDUNDANCY (shingle overlap - a LOWER bound on real redundancy)")
    print("=" * 76)
    sets = {
        d.path: shingles((ROOT / d.path).read_text(encoding="utf-8", errors="ignore"))
        for d in docs
    }
    usable = [p for p, s in sets.items() if len(s) >= 50]
    print(f"  documents large enough to compare: {len(usable)} of {len(docs)}")

    pairs: list[tuple[float, str, str, int]] = []
    for i, a in enumerate(usable):
        sa = sets[a]
        for b in usable[i + 1 :]:
            sb = sets[b]
            inter = len(sa & sb)
            if not inter:
                continue
            jaccard = inter / len(sa | sb)
            if jaccard >= NEAR_DUPLICATE:
                pairs.append((jaccard, a, b, inter))
    pairs.sort(reverse=True)

    print(f"  pairs above Jaccard {NEAR_DUPLICATE}: {len(pairs)}")
    print()
    if pairs:
        print(f"{'jaccard':>9}{'shared':>9}  documents")
        for jac, a, b, inter in pairs[:15]:
            print(f"{jac:>9.3f}{inter:>9}  {a}")
            print(f"{'':>18}  {b}")

    # Duplicated shingles across the whole corpus: how much text appears in
    # more than one document at all, which is the compressible mass.
    seen: dict[int, int] = defaultdict(int)
    for s in sets.values():
        for h in s:
            seen[h] += 1
    repeated = sum(1 for c in seen.values() if c > 1)
    print()
    print(f"  distinct shingles in corpus       {len(seen):,}")
    print(
        f"  shingles appearing in >1 document {repeated:,} "
        f"({repeated / len(seen) * 100:.1f}%)"
    )

    print()
    print("  ORPHAN CANDIDATES (no inbound link, no outbound link):")
    orphans = [d for d in docs if d.inbound == 0 and d.outbound == 0]
    orphan_tokens = sum(d.tokens for d in orphans)
    print(
        f"  {len(orphans)} files, {orphan_tokens:,} tokens "
        f"({orphan_tokens / total_tokens * 100:.1f}% of the corpus)"
    )
    print("  NOTE: an orphan in the link graph is not proven unused. A human")
    print("  may open it directly. This is a CANDIDATE list, not a verdict.")

    result = {
        "caveats": {
            "tokenizer": (
                "cl100k_base (OpenAI), not Claude's. Token figures are "
                "ESTIMATES with roughly +/-10-20% error."
            ),
            "duplication": (
                "shingle overlap measures copied text, not restated meaning; "
                "it is a LOWER bound on redundancy"
            ),
            "orphans": (
                "absence of a markdown link does not prove a document is "
                "unused; candidates only"
            ),
        },
        "state": {
            "head_date": today,
            "markdown_files": len(docs),
            "markdown_bytes": total_bytes,
            "markdown_tokens_est": total_tokens,
            "chars_per_token": round(total_bytes / total_tokens, 2),
            "python_files": len(src),
            "python_bytes": src_bytes,
        },
        "documents": [d._asdict() for d in docs],
        "by_directory": {
            key: {
                "tokens": sum(d.tokens for d in group),
                "files": len(group),
            }
            for key, group in by_dir.items()
        },
        "redundancy": {
            "comparable_documents": len(usable),
            "jaccard_threshold": NEAR_DUPLICATE,
            "pairs_above_threshold": len(pairs),
            "top_pairs": [
                {"jaccard": round(j, 4), "a": a, "b": b, "shared_shingles": n}
                for j, a, b, n in pairs[:40]
            ],
            "distinct_shingles": len(seen),
            "shingles_in_multiple_documents": repeated,
        },
        "orphan_candidates": {
            "count": len(orphans),
            "tokens": orphan_tokens,
            "paths": [d.path for d in orphans],
        },
    }
    path = OUT / "inventory.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
