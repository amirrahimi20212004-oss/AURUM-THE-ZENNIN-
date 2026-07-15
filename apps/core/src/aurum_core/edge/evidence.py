"""Evidence-status grading (Milestone 17 "EVIDENCE RULES"): "No
statistical confidence may be displayed until minimum sample thresholds
are satisfied... Every metric must expose one of: SUPPORTED /
UNSUPPORTED / INSUFFICIENT_SAMPLE. Never fabricate certainty."

This module is a thin, generic wrapper over `edge.metrics`/`edge.
calibration`'s own already-computed output — it grades, it never
recomputes. A metric's *value* is unchanged by grading (grading never
clamps, rounds, or hides a number); grading only attaches the honest
status a human reader needs to interpret that value correctly:

- **`INSUFFICIENT_SAMPLE`** — the group has fewer resolved observations
  than the metric's own stated minimum (`edge.metrics.
  MIN_SAMPLE_SIZE_FOR_EDGE_METRICS` / `edge.calibration.
  MIN_SAMPLE_SIZE_FOR_CALIBRATION`) — the value may still be present
  (nothing here is deleted), but must not be read as reliable.
- **`UNSUPPORTED`** — the sample is large enough, but this particular
  metric could not be computed at all (e.g. no losses at all, so
  `profit_factor` is `None`) — a structural absence, not a small-sample
  problem.
- **`SUPPORTED`** — the sample meets the minimum and the metric has a
  computed value.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from decimal import Decimal
from typing import Literal

from aurum_core.edge.calibration import (
    MIN_SAMPLE_SIZE_FOR_CALIBRATION,
    CalibrationReport,
)
from aurum_core.edge.metrics import MIN_SAMPLE_SIZE_FOR_EDGE_METRICS, EdgeMetrics

EvidenceStatus = Literal["SUPPORTED", "UNSUPPORTED", "INSUFFICIENT_SAMPLE"]

ALL_EVIDENCE_STATUSES: frozenset[str] = frozenset(
    {"SUPPORTED", "UNSUPPORTED", "INSUFFICIENT_SAMPLE"}
)

_NON_GRADED_FIELDS = frozenset(
    {
        "sample_count",
        "resolved_count",
        "meets_minimum_sample",
        "buckets",
        "confidence_distribution",
    }
)
"""Fields on `EdgeMetrics`/`CalibrationReport` that are not themselves a
gradable scalar metric — sample-size bookkeeping, an already-derived
boolean flag, or a structural (tuple/dict) sub-report. Grading these
would either be meaningless (grading a count against itself) or require
a different, per-bucket grading scheme (`buckets` already carries its
own `sample_count` per bucket — see `edge.calibration.ProbabilityBucket`)."""


def evaluate_evidence_status(
    *, value: object, resolved_count: int, min_sample_size: int
) -> EvidenceStatus:
    """The one place this module decides a status — every grading
    function below calls this and nothing else, so the three-way
    decision can never drift between metrics."""
    if resolved_count < min_sample_size:
        return "INSUFFICIENT_SAMPLE"
    if value is None:
        return "UNSUPPORTED"
    return "SUPPORTED"


def _is_gradable_scalar(value: object) -> bool:
    """`True` for `None` (an honestly-absent metric, still gradable) or
    a plain `Decimal`/`int` value. `bool` is deliberately excluded even
    though `bool` is an `int` subclass in Python — `meets_minimum_sample`
    is a derived flag, not a metric to grade."""
    if value is None:
        return True
    if isinstance(value, bool):
        return False
    return isinstance(value, (Decimal, int))


@dataclass(frozen=True, slots=True, kw_only=True)
class GradedMetrics:
    resolved_count: int
    min_sample_size: int
    statuses: dict[str, EvidenceStatus]


def grade_edge_metrics(
    metrics: EdgeMetrics, *, min_sample_size: int | None = None
) -> GradedMetrics:
    """Grades every scalar field on `metrics` (every field except the
    two count fields themselves). `min_sample_size` defaults to `edge.
    metrics.MIN_SAMPLE_SIZE_FOR_EDGE_METRICS`."""
    threshold = (
        min_sample_size
        if min_sample_size is not None
        else MIN_SAMPLE_SIZE_FOR_EDGE_METRICS
    )
    statuses: dict[str, EvidenceStatus] = {}
    for f in fields(metrics):
        if f.name in _NON_GRADED_FIELDS:
            continue
        value = getattr(metrics, f.name)
        if not _is_gradable_scalar(value):
            continue
        statuses[f.name] = evaluate_evidence_status(
            value=value,
            resolved_count=metrics.resolved_count,
            min_sample_size=threshold,
        )
    return GradedMetrics(
        resolved_count=metrics.resolved_count,
        min_sample_size=threshold,
        statuses=statuses,
    )


def grade_calibration_report(
    report: CalibrationReport, *, min_sample_size: int | None = None
) -> GradedMetrics:
    """Grades every scalar field on `report` — mirrors
    `grade_edge_metrics` exactly, over `edge.calibration`'s own minimum
    (`MIN_SAMPLE_SIZE_FOR_CALIBRATION`) by default."""
    threshold = (
        min_sample_size
        if min_sample_size is not None
        else MIN_SAMPLE_SIZE_FOR_CALIBRATION
    )
    statuses: dict[str, EvidenceStatus] = {}
    for f in fields(report):
        if f.name in _NON_GRADED_FIELDS:
            continue
        value = getattr(report, f.name)
        if not _is_gradable_scalar(value):
            continue
        statuses[f.name] = evaluate_evidence_status(
            value=value, resolved_count=report.resolved_count, min_sample_size=threshold
        )
    return GradedMetrics(
        resolved_count=report.resolved_count,
        min_sample_size=threshold,
        statuses=statuses,
    )
