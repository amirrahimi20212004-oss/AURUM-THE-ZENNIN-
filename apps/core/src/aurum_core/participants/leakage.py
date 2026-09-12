"""Leakage validation for an attached corpus.

The participant layer's whole contract is that no feature uses information that
was not public at the state's evaluation time. This module checks that claim
against a built corpus rather than trusting the attachment code, and it
quantifies what the naive alternative would have cost — the number M89 measured
at **60.84%**.

`validate_no_leakage` returns a report; it does not raise. Callers decide
whether a violation is fatal. The scripts that build corpora exit non-zero on
any violation.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any


@dataclass
class LeakageReport:
    """What a corpus's participant attachments actually respect."""

    rows_checked: int = 0
    rows_with_cot: int = 0
    violations: int = 0
    violating_examples: list[dict[str, Any]] = field(default_factory=list)
    naive_join_would_leak: int = 0
    max_negative_staleness_days: int = 0

    @property
    def clean(self) -> bool:
        return self.violations == 0

    @property
    def violation_rate(self) -> float:
        return self.violations / self.rows_with_cot if self.rows_with_cot else 0.0

    @property
    def naive_leak_rate(self) -> float:
        """Fraction of rows a snapshot-date join would have contaminated."""
        return (
            self.naive_join_would_leak / self.rows_with_cot
            if self.rows_with_cot
            else 0.0
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "rows_checked": self.rows_checked,
            "rows_with_cot": self.rows_with_cot,
            "violations": self.violations,
            "violation_rate": self.violation_rate,
            "clean": self.clean,
            "naive_join_would_leak": self.naive_join_would_leak,
            "naive_leak_rate": self.naive_leak_rate,
            "max_negative_staleness_days": self.max_negative_staleness_days,
            "violating_examples": self.violating_examples[:10],
        }


def validate_no_leakage(
    rows: Iterable[Mapping[str, Any]],
    *,
    time_key: str = "t",
    release_key: str = "cot_release_date",
    snapshot_key: str = "cot_snapshot_date",
    max_examples: int = 10,
) -> LeakageReport:
    """Assert every attached COT report was public at its state's time.

    A row violates when its state time precedes the RELEASE date of the report
    attached to it. Separately, the report counts how many rows a naive
    snapshot-date join would have contaminated — the state time falling between
    the snapshot and the release — which is the quantity to compare against
    M89's 60.84%.
    """
    report = LeakageReport()
    for row in rows:
        report.rows_checked += 1
        t = row.get(time_key)
        release = row.get(release_key)
        if not t or not release:
            continue
        report.rows_with_cot += 1
        day = str(t)[:10]
        rel = str(release)[:10]
        if day < rel:
            report.violations += 1
            lag = _days_between(rel, day)
            report.max_negative_staleness_days = min(
                report.max_negative_staleness_days, lag
            )
            if len(report.violating_examples) < max_examples:
                report.violating_examples.append(
                    {
                        "state_time": str(t),
                        "release_date": rel,
                        "snapshot_date": str(row.get(snapshot_key)),
                        "days_early": -lag,
                    }
                )
        snapshot = row.get(snapshot_key)
        if snapshot:
            snap = str(snapshot)[:10]
            if snap <= day < rel:
                report.naive_join_would_leak += 1
    return report


def _days_between(a: str, b: str) -> int:
    from datetime import date

    ya, ma, da = (int(x) for x in a[:10].split("-"))
    yb, mb, db = (int(x) for x in b[:10].split("-"))
    return (date(yb, mb, db) - date(ya, ma, da)).days
