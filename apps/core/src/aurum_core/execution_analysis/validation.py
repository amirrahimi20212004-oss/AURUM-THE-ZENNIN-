"""Evidence grading (Milestone 19 "Evidence": "Every metric must
include evidence grading: SUPPORTED / INSUFFICIENT_SAMPLE /
UNSUPPORTED. Never fabricate values."). This module owns the one
threshold every aggregate/report in this package is gated on, and
delegates the actual three-way decision to `edge.evidence.
evaluate_evidence_status` — the identical rule already established
there, never reimplemented a second way (mirrors `probability.
validation`'s own identical choice, Milestone 18).
"""

from __future__ import annotations

from aurum_core.edge import EvidenceStatus, evaluate_evidence_status

MIN_SAMPLE_SIZE_FOR_EXECUTION_ANALYSIS = 30
"""[RESEARCH DEFAULT — UNVALIDATED]. Identical to `edge.metrics.
MIN_SAMPLE_SIZE_FOR_EDGE_METRICS` / `edge.calibration.
MIN_SAMPLE_SIZE_FOR_CALIBRATION` / `probability.validation.
MIN_SAMPLE_SIZE_FOR_PROBABILITY` — the same conventional statistical
rule-of-thumb minimum already used throughout this platform, not a
new, independently-chosen number."""


def meets_minimum_sample(
    resolved_count: int,
    *,
    min_sample_size: int = MIN_SAMPLE_SIZE_FOR_EXECUTION_ANALYSIS,
) -> bool:
    return resolved_count >= min_sample_size


def evaluate_execution_evidence_grade(
    *,
    resolved_count: int,
    value: object,
    min_sample_size: int = MIN_SAMPLE_SIZE_FOR_EXECUTION_ANALYSIS,
) -> EvidenceStatus:
    """Delegates to `edge.evidence.evaluate_evidence_status` —
    `INSUFFICIENT_SAMPLE` below the threshold, `UNSUPPORTED` when the
    sample is large enough but `value` is structurally `None`,
    `SUPPORTED` otherwise."""
    return evaluate_evidence_status(
        value=value, resolved_count=resolved_count, min_sample_size=min_sample_size
    )
