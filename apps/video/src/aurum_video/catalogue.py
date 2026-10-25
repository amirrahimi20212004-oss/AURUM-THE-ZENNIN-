"""Which experiments could become videos, and what each one lacks.

Readiness is decided by files that are committed, never by what a
write-up says exists. An experiment is replay-ready only with both
timestamped candles and a timestamped trade ledger in the repository.

Levels:
  REPLAY_READY      adapter + committed candles + timestamped trades
  STATS_READY       adapter exists; aggregate statistics only
  LEDGER_NO_PRICES  a committed trade ledger, but no candles to replay it on
  NEEDS_ADAPTER     verdict and machine-readable results, not yet mapped
  NOT_READY         no verdict or no machine-readable results
"""

from __future__ import annotations

import csv
import gzip
import io
import re
from collections import defaultdict
from dataclasses import dataclass, field

from .adapters import REGISTRY
from .sources import EvidenceError, GitEvidence, _git

TOPICS: dict[str, str] = {
    "liquidity sweep": r"liquidity sweep|stop[- ]hunt|sweep of (the )?(high|low)",
    "fair value gap": r"fair value gap|\bfvg\b",
    "market structure": r"market structure|break of structure|\bbos\b|change of character",
    "vwap": r"\bvwap\b",
    "momentum": r"momentum|\btsmom\b|trend[- ]following",
    "session": r"opening range|\borb\b|session|new york open|london open",
    "risk-to-reward": r"\b\d+R\b|r-multiple|risk[- ]to[- ]reward|target multiple",
    "regime": r"\bregime",
    "execution costs": r"slippage|friction|round[- ]trip|transaction cost|spread",
    "failed hypothesis": r"no[- ]go|inconclusive|no validated edge|does not survive|false discover|rejected|fails",
    "validated discovery": r"(?<!no )validated edge|survives every|passes all gates",
}
VERDICT = re.compile(
    r"\*\*(verdict|answer|conclusion|decision)\b|^#+\s*(verdict|conclusion|decision)\b",
    re.I | re.M,
)
VERDICT_TOKEN = re.compile(r"\b(NO-GO|INCONCLUSIVE|REJECTED|ACCEPTED|NOT VALIDATED)\b")
TRADE_COLS = (
    {"exit", "exit_reason"},
    {"date", "day", "session_date", "entry_ts", "entry_time"},
)
TIME_COLS = {
    "entry_ts",
    "entry_time",
    "entry_minute",
    "entry_fill_ts_utc",
    "signal_ts_utc",
}
OHLC = {"open", "high", "low", "close"}


@dataclass
class Entry:
    ref: str
    experiment: str
    title: str = ""
    files: list[str] = field(default_factory=list)
    verdict_line: str = ""
    topics: list[str] = field(default_factory=list)
    has_json: bool = False
    ledger: list[str] = field(default_factory=list)
    timestamped_ledger: list[str] = field(default_factory=list)
    candles: list[str] = field(default_factory=list)
    adapter: bool = False

    @property
    def replay(self) -> bool:
        return bool(self.candles) and bool(self.timestamped_ledger)

    @property
    def readiness(self) -> str:
        if self.adapter and self.replay:
            return "REPLAY_READY"
        if self.adapter:
            return "STATS_READY"
        if self.ledger and not self.candles:
            return "LEDGER_NO_PRICES"
        if self.verdict_line and (self.has_json or self.ledger):
            return "NEEDS_ADAPTER"
        return "NOT_READY"

    def evidence_summary(self) -> str:
        bits = []
        if self.has_json:
            bits.append("JSON results")
        if self.ledger:
            bits.append(
                "trade ledger"
                + (" (timestamped)" if self.timestamped_ledger else " (no prices)")
            )
        if self.candles:
            bits.append("candles")
        if self.verdict_line:
            bits.append("verdict")
        return ", ".join(bits) or "write-up only"


def _header(ev: GitEvidence, path: str) -> tuple[set[str], bool]:
    """Column names, and whether there is at least one data row. A header
    with no rows is a template, not evidence."""
    raw = ev.read(path)
    if path.endswith(".gz"):
        raw = gzip.GzipFile(fileobj=io.BytesIO(raw)).read(65536)
    lines = [
        ln for ln in raw[:65536].decode(errors="replace").splitlines() if ln.strip()
    ]
    if not lines:
        return set(), False
    return {c.strip().lower() for c in next(csv.reader(lines[:1]))}, len(lines) > 1


def scan_ref(repo_dir: object, repo_name: str, ref: str) -> list[Entry]:
    from pathlib import Path

    repo = Path(str(repo_dir))
    commit = _git(repo, "rev-parse", ref).decode().strip()
    ev = GitEvidence(repo, repo_name, commit)
    try:
        listing = (
            _git(repo, "ls-tree", "-r", "--name-only", commit, "docs/evidence")
            .decode()
            .splitlines()
        )
    except EvidenceError:
        return []
    groups: dict[str, list[str]] = defaultdict(list)
    for path in listing:
        parts = path.split("/")
        if len(parts) >= 4:
            groups[parts[2]].append(path)
        elif len(parts) == 3:
            groups[parts[2].rsplit(".", 1)[0]].append(path)
    out = []
    for exp, files in sorted(groups.items()):
        e = Entry(ref=ref, experiment=exp.upper(), files=files)
        docs = sorted(f for f in files if f.endswith(".md"))
        text = ""
        for d in docs[:3]:
            text += ev.read(d).decode(errors="replace") + "\n"
        for line in text.splitlines():
            if line.startswith("# "):
                e.title = line[2:].strip()
                break
        m = VERDICT.search(text) or VERDICT_TOKEN.search(text)
        if m:
            line = text[text.rfind("\n", 0, m.start()) + 1 : text.find("\n", m.end())]
            e.verdict_line = line.strip()[:160]
        low = text.lower()
        e.topics = [
            t
            for t, pat in TOPICS.items()
            if re.search(pat, low if t != "risk-to-reward" else text, re.I)
        ]
        e.has_json = any(f.endswith(".json") for f in files)
        for f in files:
            if not f.endswith((".csv", ".csv.gz")):
                continue
            cols, has_rows = _header(ev, f)
            if not has_rows:
                continue
            if cols >= OHLC:
                e.candles.append(f)
            elif cols & TRADE_COLS[0] or ("direction" in cols and cols & TRADE_COLS[1]):
                e.ledger.append(f)
                if cols & TIME_COLS:
                    e.timestamped_ledger.append(f)
        e.adapter = e.experiment in REGISTRY
        out.append(e)
    return out


def render_markdown(entries: list[Entry]) -> str:
    counts: dict[str, int] = defaultdict(int)
    for e in entries:
        counts[e.readiness] += 1
    lines = [
        "# Aurum experiment video catalogue",
        "",
        "Generated by `aurum-video catalogue`. Readiness is decided by committed files only.",
        "",
        "| Readiness | Experiments |",
        "|---|---|",
        *(f"| {k} | {v} |" for k, v in sorted(counts.items())),
        "",
        "| Experiment ID | Branch | Strategy / title | Available evidence | Replay available | Video readiness | Topics |",
        "|---|---|---|---|---|---|---|",
    ]
    order = [
        "REPLAY_READY",
        "STATS_READY",
        "LEDGER_NO_PRICES",
        "NEEDS_ADAPTER",
        "NOT_READY",
    ]
    for e in sorted(entries, key=lambda e: (order.index(e.readiness), e.experiment)):
        replay = (
            "yes"
            if e.replay
            else ("no: no candles" if not e.candles else "no: no timestamped trades")
        )
        title = e.title.replace("|", "/")[:70]
        lines.append(
            f"| {e.experiment} | `{e.ref.removeprefix('origin/')}` | {title} | {e.evidence_summary()} | {replay} | {e.readiness} | {', '.join(e.topics)} |"
        )
    return "\n".join(lines) + "\n"
