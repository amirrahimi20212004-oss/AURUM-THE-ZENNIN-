"""Calibration (Milestone 18 "CALIBRATION": "Use existing Edge
calibration data... Everything deterministic."). This module computes
nothing of its own — it is a thin, direct re-export of `aurum_core.
edge.calibration`'s already-implemented reliability curves, Expected/
Maximum Calibration Error, confidence/probability drift, Brier score,
and calibration reports (Milestone 16, ADR-0017). Reimplementing any of
these a second way here would create exactly the two-parallel-
computations risk this platform's own single-source-of-truth
discipline exists to prevent (see `edge.calibration`'s own module
docstring). Every name below is imported, never redefined.
"""

from __future__ import annotations

from aurum_core.edge import (
    DEFAULT_BUCKET_COUNT,
    MIN_SAMPLE_SIZE_FOR_CALIBRATION,
    CalibrationReport,
    ConfidenceDrift,
    ProbabilityBucket,
    ProbabilityDrift,
    compute_brier_score,
    compute_calibration_error,
    compute_calibration_ratio,
    compute_confidence_distribution,
    compute_confidence_drift,
    compute_estimated_probability,
    compute_expected_calibration_error,
    compute_maximum_calibration_error,
    compute_observed_win_rate,
    compute_probability_buckets,
    compute_probability_drift,
    generate_calibration_report,
)

__all__ = [
    "DEFAULT_BUCKET_COUNT",
    "MIN_SAMPLE_SIZE_FOR_CALIBRATION",
    "CalibrationReport",
    "ConfidenceDrift",
    "ProbabilityBucket",
    "ProbabilityDrift",
    "compute_brier_score",
    "compute_calibration_error",
    "compute_calibration_ratio",
    "compute_confidence_distribution",
    "compute_confidence_drift",
    "compute_estimated_probability",
    "compute_expected_calibration_error",
    "compute_maximum_calibration_error",
    "compute_observed_win_rate",
    "compute_probability_buckets",
    "compute_probability_drift",
    "generate_calibration_report",
]
