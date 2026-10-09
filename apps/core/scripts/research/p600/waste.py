"""P600 Phase 5: what did the research programme actually buy?

The brief asks for hours spent, knowledge gained and decision value per
milestone. Two of those three are measurable from the repository itself and
one is not, so this script measures the two and states the third's basis.

**Hours are not measured; elapsed wall-clock is.** Git records when commits
landed, not when work happened. The elapsed figure here runs from the
previous milestone's last commit to this milestone's last commit, which is
an UPPER BOUND that includes every gap, every night and every unrelated
task. It is reported as a bound and never as effort.

**Decision value is graded from two measurable proxies, not from opinion:**

* *Reachable today* - did the milestone leave source that something can
  still call? Measured by the static import audit in
  `docs/evidence/programme-review/reachability.py`.
* *Cited later* - did a later milestone's evidence document reference this
  one? Measured by counting cross-references in `docs/evidence/`.

A milestone that left no reachable code and was never cited again did not
change what Aurum does or what it believes. That is the operational
definition of waste used here, and it is deliberately narrow: it does not
say the work was wrong, only that nothing downstream moved because of it.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[5]
EVIDENCE = ROOT / "docs" / "evidence"
OUT = EVIDENCE / "p600"

# Ordered oldest to newest. The doc directory is also the citation target
# a later milestone would reference.
MILESTONES: tuple[tuple[str, str], ...] = (
    ("M100", "m100"),
    ("M101", "m101"),
    ("M102", "m102"),
    ("M103", "m103"),
    ("M104", "m104"),
    ("M105", "m105"),
    ("M106", "m106"),
    ("M107", "m107"),
    ("M108", "m108"),
    ("M109", "m109"),
    ("P350", "p350"),
    ("P351", "p351"),
    ("P400", "p400"),
    ("P401", "p401"),
    ("P402", "p402"),
    ("P403", "p403"),
    ("P404", "p404"),
    ("P500", "p500"),
)

# Modules each milestone contributed, for the reachability lookup. Empty
# means the milestone contributed research scripts and evidence only, which
# is not a criticism -- a study is allowed to leave no library behind.
CONTRIBUTED: dict[str, tuple[str, ...]] = {
    "M100": ("forecast",),
    "M101": ("forecast",),
    "M102": ("forecast",),
    "M103": ("forecast",),
    "M104": ("causal_discovery",),
    "M105": (),
    "M106": (),
    "M107": (),
    "M108": (),
    "M109": (),
    "P350": ("capital",),
    "P351": ("capital",),
    "P400": ("geometry",),
    "P401": ("geometry",),
    "P402": ("execution",),
    "P403": ("execution",),
    "P404": ("execution",),
    "P500": (),
}


class Row(NamedTuple):
    """One milestone's measured footprint."""

    tag: str
    commits: int
    first: str
    last: str
    elapsed_hours: float
    source_added: int
    evidence_lines: int
    modules: tuple[str, ...]
    reachable: bool | None
    cited_by: tuple[str, ...]


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout


def commits_for(tag: str) -> list[str]:
    """Commits whose subject names this milestone.

    Matched on `TAG:` or `TAG ` or `TAG-` at a word boundary so that M10
    does not swallow M100, and a bundled subject such as "M101-M103" is
    counted for every milestone it names.
    """
    out: list[str] = []
    pattern = re.compile(rf"\b{tag}\b", re.IGNORECASE)
    for line in git("log", "--format=%h%x1f%s").splitlines():
        sha, _, subject = line.partition("\x1f")
        if pattern.search(subject):
            out.append(sha)
    return out


def timestamp(sha: str) -> int:
    return int(git("show", "-s", "--format=%at", sha).strip())


def insertions(shas: list[str]) -> int:
    """Lines added across these commits, excluding evidence and lockfiles.

    Evidence documents are counted separately; a lockfile churns for
    reasons that have nothing to do with the milestone's content.
    """
    total = 0
    for sha in shas:
        for line in git("show", "--numstat", "--format=", sha).splitlines():
            parts = line.split("\t")
            if len(parts) != 3 or parts[0] == "-":
                continue
            added, _, path = parts
            if path.startswith("docs/") or path.endswith((".lock", ".json")):
                continue
            total += int(added)
    return total


def reachable_modules() -> tuple[set[str], str]:
    """Modules the static import audit can reach, and the audit's own output."""
    proc = subprocess.run(
        [sys.executable, "docs/evidence/programme-review/reachability.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    # The audit prints unreachable modules under a heading; anything it
    # does not list as unreachable and that exists on disk is reachable.
    unreachable: set[str] = set()
    in_list = False
    for line in proc.stdout.splitlines():
        if line.startswith("largest unreachable modules:"):
            in_list = True
            continue
        if in_list:
            parts = line.split()
            if len(parts) == 2 and parts[1].replace(",", "").isdigit():
                unreachable.add(parts[0])
    src = ROOT / "apps" / "core" / "src" / "aurum_core"
    every = {
        d.name for d in src.iterdir() if d.is_dir() and not d.name.startswith("__")
    }
    return every - unreachable, proc.stdout


def citations(slug: str, later: list[str]) -> tuple[str, ...]:
    """Later milestone documents that reference this milestone's evidence."""
    found: list[str] = []
    for other in later:
        doc_dir = EVIDENCE / other
        if not doc_dir.is_dir():
            continue
        text = "\n".join(
            p.read_text(encoding="utf-8", errors="ignore")
            for p in doc_dir.rglob("*.md")
        )
        if re.search(rf"\b{slug}\b", text, re.IGNORECASE):
            found.append(other.upper())
    return tuple(found)


def evidence_lines(slug: str) -> int:
    doc_dir = EVIDENCE / slug
    if not doc_dir.is_dir():
        return 0
    return sum(
        len(p.read_text(encoding="utf-8", errors="ignore").splitlines())
        for p in doc_dir.rglob("*.md")
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    reachable, audit_text = reachable_modules()

    rows: list[Row] = []
    previous_end: int | None = None
    slugs = [slug for _, slug in MILESTONES]

    for index, (tag, slug) in enumerate(MILESTONES):
        shas = commits_for(tag)
        if not shas:
            continue
        stamps = sorted(timestamp(s) for s in shas)
        start, end = stamps[0], stamps[-1]
        # Upper bound: from the previous milestone's end, so idle time is
        # attributed rather than silently dropped.
        base = previous_end if previous_end is not None else start
        elapsed = max(0.0, (end - base) / 3600.0)
        previous_end = end

        mods = CONTRIBUTED.get(tag, ())
        is_reachable: bool | None = None
        if mods:
            is_reachable = all(m in reachable for m in mods)

        rows.append(
            Row(
                tag=tag,
                commits=len(shas),
                first=git(
                    "show", "-s", "--format=%ad", "--date=short", shas[-1]
                ).strip(),
                last=git("show", "-s", "--format=%ad", "--date=short", shas[0]).strip(),
                elapsed_hours=round(elapsed, 1),
                source_added=insertions(shas),
                evidence_lines=evidence_lines(slug),
                modules=mods,
                reachable=is_reachable,
                cited_by=citations(slug, slugs[index + 1 :]),
            )
        )

    print(
        f"{'milestone':<10}{'elapsed h':>10}{'src +':>9}{'docs':>7}"
        f"{'reachable':>11}{'cited by':>10}"
    )
    for row in rows:
        reach = "n/a" if row.reachable is None else ("yes" if row.reachable else "NO")
        print(
            f"{row.tag:<10}{row.elapsed_hours:>10.1f}{row.source_added:>9}"
            f"{row.evidence_lines:>7}{reach:>11}{len(row.cited_by):>10}"
        )

    total_elapsed = sum(r.elapsed_hours for r in rows)
    total_src = sum(r.source_added for r in rows)
    total_docs = sum(r.evidence_lines for r in rows)
    orphans = [r.tag for r in rows if not r.cited_by and r.reachable is not True]
    unreachable_builds = [r.tag for r in rows if r.reachable is False]

    print(f"\n{'TOTAL':<10}{total_elapsed:>10.1f}{total_src:>9}{total_docs:>7}")
    print(
        f"\nmilestones leaving neither reachable code nor a citation: "
        f"{len(orphans)} of {len(rows)}"
    )
    if orphans:
        print("  " + ", ".join(orphans))
    print(
        f"milestones whose contributed module is unreachable today: "
        f"{len(unreachable_builds)}"
    )
    if unreachable_builds:
        print("  " + ", ".join(unreachable_builds))

    dead = [
        line
        for line in audit_text.splitlines()
        if line.startswith(("source", "tests guarding", "total dead", "modules"))
    ]
    print("\nreachability audit, measured now:")
    for line in dead:
        print("  " + line)

    result = {
        "caveat": (
            "elapsed_hours is wall-clock between commits and is an UPPER "
            "BOUND on effort, not a measurement of it"
        ),
        "milestones": [r._asdict() for r in rows],
        "totals": {
            "elapsed_hours_upper_bound": round(total_elapsed, 1),
            "source_lines_added": total_src,
            "evidence_lines": total_docs,
            "milestones_without_code_or_citation": orphans,
            "milestones_with_unreachable_module": unreachable_builds,
        },
        "reachability_audit": audit_text,
    }
    path = OUT / "waste.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(f"\nwrote {path}")


if __name__ == "__main__":
    main()
