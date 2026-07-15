"""The Probability Decision Engine (Milestone 18 "ENGINE
REQUIREMENTS"): `estimate_probability` is the one function that
assembles every required output — win/loss probability, expected R
multiple, expected drawdown, expected profit factor, expected payoff
ratio, confidence interval, sample size, calibration error, evidence
grade — into a single `ProbabilityEstimate`. It is a pure reduction
over an already-supplied `EdgeObservation` list; it never queries a
database itself (every `edge` accessor that reads from storage —
`edge.list_edge_observations` — is a decision the *caller* makes, not
this module, mirroring `edge.reports`' own "pure functions over a
caller-supplied list" shape exactly).

**This is not an AI.** Every value is a deterministic statistical
reduction (closed-form `Decimal` arithmetic) or a direct pass-through
of an already-computed `edge` object — no fitting, no optimisation, no
randomness, no learned model of any kind.
"""

from __future__ import annotations

from decimal import Decimal

from aurum_core.edge import (
    MIN_SAMPLE_SIZE_FOR_CALIBRATION,
    EdgeObservation,
    evaluate_evidence_status,
    generate_calibration_report,
    generate_edge_metrics,
    grade_edge_metrics,
)
from aurum_core.probability.bayesian import (
    compute_beta_posterior,
    compute_posterior_mean,
)
from aurum_core.probability.confidence import compute_confidence_interval
from aurum_core.probability.models import DataFreshness, ProbabilityEstimate
from aurum_core.probability.validation import (
    MIN_SAMPLE_SIZE_FOR_PROBABILITY,
    count_resolved_binary_observations,
    evaluate_probability_evidence_grade,
)


def _compute_data_freshness(observations: list[EdgeObservation]) -> DataFreshness:
    if not observations:
        return DataFreshness(
            earliest_recorded_at=None, latest_recorded_at=None, span_days=None
        )
    earliest = min(o.recorded_at for o in observations)
    latest = max(o.recorded_at for o in observations)
    delta = latest - earliest
    span_days = Decimal(delta.days) + Decimal(delta.seconds) / Decimal(86400)
    return DataFreshness(
        earliest_recorded_at=earliest, latest_recorded_at=latest, span_days=span_days
    )


def estimate_probability(
    observations: list[EdgeObservation],
    *,
    min_sample_size: int = MIN_SAMPLE_SIZE_FOR_PROBABILITY,
) -> ProbabilityEstimate:
    """Assembles one `ProbabilityEstimate` from `observations` (the
    whole population, or any conditional slice `probability.filters`
    produced — this function does not care which).

    Steps: (1) `edge.generate_edge_metrics`/`generate_calibration_report`
    computed directly, unchanged (Expected R/Drawdown/Profit Factor/
    Payoff Ratio, calibration error); (2) `edge.grade_edge_metrics`
    for per-field SUPPORTED/UNSUPPORTED/INSUFFICIENT_SAMPLE grading;
    (3) the Beta-Binomial posterior (`probability.bayesian`) over
    resolved win/loss observations; (4) below `min_sample_size`
    resolved observations, `win_probability`/`loss_probability`/
    `confidence_interval` are `None` — never fabricated (`probability.
    validation`'s own rule); at or above it, the posterior mean and a
    calibration-aware confidence interval (`probability.confidence`)
    are computed. `loss_probability` is the exact Bayesian complement
    `1 - win_probability` (this binary model has no third outcome to
    account for) — never a separately-estimated quantity that could
    numerically disagree with `win_probability`.
    """
    resolved_count = count_resolved_binary_observations(observations)
    edge_metrics = generate_edge_metrics(observations)
    graded_metrics = grade_edge_metrics(edge_metrics)
    calibration = generate_calibration_report(observations)
    posterior = compute_beta_posterior(observations)

    win_probability = None
    loss_probability = None
    confidence_interval = None
    if resolved_count >= min_sample_size:
        win_probability = compute_posterior_mean(posterior)
        loss_probability = Decimal(1) - win_probability
        confidence_interval = compute_confidence_interval(
            posterior, calibration_error=calibration.calibration_error
        )

    evidence_grade = evaluate_probability_evidence_grade(
        resolved_count=resolved_count,
        win_probability=win_probability,
        min_sample_size=min_sample_size,
    )
    calibration_status = evaluate_evidence_status(
        value=calibration.calibration_error,
        resolved_count=calibration.resolved_count,
        min_sample_size=MIN_SAMPLE_SIZE_FOR_CALIBRATION,
    )

    return ProbabilityEstimate(
        sample_count=len(observations),
        resolved_count=resolved_count,
        edge_metrics=edge_metrics,
        graded_metrics=graded_metrics,
        calibration=calibration,
        posterior=posterior,
        win_probability=win_probability,
        loss_probability=loss_probability,
        confidence_interval=confidence_interval,
        evidence_grade=evidence_grade,
        calibration_status=calibration_status,
        data_freshness=_compute_data_freshness(observations),
    )
