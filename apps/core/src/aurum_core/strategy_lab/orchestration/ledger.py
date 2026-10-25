"""Append-only, hash-chained records: the evidence ledger and research
memory (directive §17, §25).

`EvidenceLedger` is the **authoritative** record of every completed
experiment (MLflow, when enabled, is a mirror of it, never a substitute).
`ResearchMemory` records what the evidence *means*: hypotheses, status
changes, failures and their diagnoses, data and execution limitations,
follow-up proposals.

Each line carries `prev` (the previous line's hash) and `hash` (SHA-256
of its own canonical content plus `prev`). `verify()` recomputes the
chain; editing, deleting or reordering any past line breaks it.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aurum_core.strategy_lab.vocabulary import require_legal_status_transition

GENESIS = "0" * 64


class LedgerCorruptError(RuntimeError):
    pass


def _canonical(record: dict[str, Any]) -> str:
    return json.dumps(record, sort_keys=True, separators=(",", ":"), default=str)


class AppendOnlyLog:
    def __init__(self, path: Path) -> None:
        self._path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(exist_ok=True)
        self._last = self._tail_hash()

    def _tail_hash(self) -> str:
        last = GENESIS
        with self._path.open(encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    last = json.loads(line)["hash"]
        return last

    def append(self, kind: str, body: dict[str, Any]) -> dict[str, Any]:
        record = {
            "kind": kind,
            "ts": datetime.now(tz=UTC).isoformat(),
            "body": body,
            "prev": self._last,
        }
        digest = hashlib.sha256(_canonical(record).encode()).hexdigest()
        record["hash"] = digest
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(_canonical(record) + "\n")
            handle.flush()
        self._last = digest
        return record

    def records(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        with self._path.open(encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    out.append(json.loads(line))
        return out

    def verify(self) -> int:
        prev = GENESIS
        count = 0
        for record in self.records():
            claimed = record.pop("hash")
            if record["prev"] != prev:
                raise LedgerCorruptError(
                    f"{self._path}: chain broken at record {count}"
                )
            actual = hashlib.sha256(_canonical(record).encode()).hexdigest()
            if actual != claimed:
                raise LedgerCorruptError(f"{self._path}: record {count} was modified")
            prev = claimed
            count += 1
        return count


class EvidenceLedger(AppendOnlyLog):
    def record_result(
        self, result: dict[str, Any], *, code_commit: str, summary: dict[str, Any]
    ) -> None:
        result_hash = hashlib.sha256(_canonical(result).encode()).hexdigest()
        self.append(
            "experiment_result",
            {
                "experiment_id": result["experiment_id"],
                "strategy_id": result["strategy_id"],
                "family_id": result["family_id"],
                "partition": result["partition"],
                "dataset_fingerprint": result["dataset_fingerprint"],
                "source_origin": result["source_origin"],
                "engineering_only": result["engineering_only"],
                "result_sha256": result_hash,
                "code_commit": code_commit,
                "summary": summary,
            },
        )

    def record_blocked(
        self, experiment_id: str, *, strategy_id: str, family_id: str, reason: str
    ) -> None:
        self.append(
            "experiment_blocked",
            {
                "experiment_id": experiment_id,
                "strategy_id": strategy_id,
                "family_id": family_id,
                "reason": reason,
            },
        )

    def record_failure(self, experiment_id: str, *, error: str, final: bool) -> None:
        self.append(
            "experiment_error",
            {"experiment_id": experiment_id, "error": error[:2000], "final": final},
        )


@dataclass(frozen=True, slots=True)
class StatusEntry:
    subject: str
    status: str
    reason: str
    ts: str
    evidence: tuple[str, ...]


class ResearchMemory(AppendOnlyLog):
    """Subjects are `strategy_id@instrument_key` (a hypothesis on one
    market). Status changes are validated against the legal transition
    table, so FAILED cannot silently become PROMISING without new
    evidence being cited."""

    def hypothesis(
        self,
        subject: str,
        *,
        statement: str,
        rationale: str,
        parent: str | None = None,
        origin: str = "registry",
    ) -> None:
        self.append(
            "hypothesis",
            {
                "subject": subject,
                "statement": statement,
                "rationale": rationale,
                "parent": parent,
                "origin": origin,
            },
        )

    def set_status(
        self, subject: str, status: str, *, reason: str, evidence: list[str]
    ) -> None:
        current = self.status_of(subject)
        current_status = current.status if current else "UNTESTED"
        if current_status != status or status in (
            "FAILED",
            "INCONCLUSIVE",
            "PROMISING",
            "VALIDATED",
        ):
            require_legal_status_transition(current_status, status)
        if status in ("PROMISING", "VALIDATED") and not evidence:
            raise ValueError(f"{status} requires cited evidence")
        self.append(
            "status",
            {
                "subject": subject,
                "status": status,
                "reason": reason,
                "evidence": evidence,
                "previous": current_status,
            },
        )

    def failure(
        self,
        subject: str,
        *,
        explanation: str,
        diagnosis: list[str],
        evidence: list[str],
    ) -> None:
        self.append(
            "failure",
            {
                "subject": subject,
                "explanation": explanation,
                "diagnosis": diagnosis,
                "evidence": evidence,
            },
        )

    def limitation(self, subject: str, *, kind: str, detail: str) -> None:
        self.append("limitation", {"subject": subject, "kind": kind, "detail": detail})

    def follow_up(
        self,
        subject: str,
        *,
        proposal: str,
        reason: str,
        parent_evidence: list[str],
        priority: float,
    ) -> None:
        self.append(
            "follow_up",
            {
                "subject": subject,
                "proposal": proposal,
                "reason": reason,
                "parent_evidence": parent_evidence,
                "priority": priority,
            },
        )

    def status_of(self, subject: str) -> StatusEntry | None:
        latest: StatusEntry | None = None
        for r in self.records():
            if r["kind"] == "status" and r["body"]["subject"] == subject:
                b = r["body"]
                latest = StatusEntry(
                    subject, b["status"], b["reason"], r["ts"], tuple(b["evidence"])
                )
        return latest

    def all_statuses(self) -> dict[str, StatusEntry]:
        out: dict[str, StatusEntry] = {}
        for r in self.records():
            if r["kind"] == "status":
                b = r["body"]
                out[b["subject"]] = StatusEntry(
                    b["subject"],
                    b["status"],
                    b["reason"],
                    r["ts"],
                    tuple(b["evidence"]),
                )
        return out

    def by_kind(self) -> dict[str, int]:
        counts: dict[str, int] = defaultdict(int)
        for r in self.records():
            counts[r["kind"]] += 1
        return dict(counts)
