"""Sample-size/evidence gating (Milestone 18 "EVIDENCE RULES": "No
probability may be returned without evidence"; "CONDITIONAL
PROBABILITIES": "Only combinations with statistically sufficient
evidence may produce probabilities. Otherwise return:
INSUFFICIENT_SAMPLE. Never fabricate values."). This module owns the
one threshold `probability.engine` gates every output against — never
duplicated as a second literal elsewhere in this package.
"""

from __future__ import annotations

from aurum_core.edge import EdgeObservation, EvidenceStatus, evaluate_evidence_status

MIN_SAMPLE_SIZE_FOR_PROBABILITY = 30
"""[RESEARCH DEFAULT — UNVALIDATED]. Identical to `edge.metrics.
MIN_SAMPLE_SIZE_FOR_EDGE_METRICS` / `edge.calibration.
MIN_SAMPLE_SIZE_FOR_CALIBRATION` — the same conventional
statistical rule-of-thumb minimum already used throughout this
platform, not a new, independently-chosen number. Below this many
resolved (win/loss) observations, `probability.engine.
estimate_probability` returns `INSUFFICIENT_SAMPLE` and every
probability-shaped field (`win_probability`, `loss_probability`,
`confidence_interval`) is `None` — not merely flagged, genuinely
absent (see `probability.models.ProbabilityEstimate`'s own
"never-fabricate rule")."""


def meets_minimum_sample(
    resolved_count: int, *, min_sample_size: int = MIN_SAMPLE_SIZE_FOR_PROBABILITY
) -> bool:
    return resolved_count >= min_sample_size


def count_resolved_binary_observations(observations: list[EdgeObservation]) -> int:
    """The denominator this module's threshold applies to — resolved
    (win/loss) observations only, identical restriction to
    `probability.bayesian`'s own Binomial likelihood (breakeven/
    unresolved trades carry no binary win/loss evidence)."""
    return sum(1 for o in observations if o.outcome in ("win", "loss"))


def evaluate_probability_evidence_grade(
    *,
    resolved_count: int,
    win_probability: object,
    min_sample_size: int = MIN_SAMPLE_SIZE_FOR_PROBABILITY,
) -> EvidenceStatus:
    """Delegates to `edge.evidence.evaluate_evidence_status` — the
    identical SUPPORTED/UNSUPPORTED/INSUFFICIENT_SAMPLE decision rule
    already established there, applied to this module's own win-
    probability output rather than an `EdgeMetrics` field."""
    return evaluate_evidence_status(
        value=win_probability,
        resolved_count=resolved_count,
        min_sample_size=min_sample_size,
    )
