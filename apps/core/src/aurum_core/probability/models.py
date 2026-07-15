"""Value types for the Probability Decision Engine (Milestone 18, ADR-0019,
`docs/32`). Every dataclass here is a pure, immutable value — no
behaviour, no I/O, no database, mirroring `edge.metrics.EdgeMetrics`/
`edge.calibration.CalibrationReport`'s own shape exactly. This module
owns no database table: `probability` is a stateless computation layer
over `EdgeObservation`s that already exist (see the package `__init__.py`
docstring and ADR-0019 for the schema-less design rationale).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.edge import (
    CalibrationReport,
    EdgeMetrics,
    EvidenceStatus,
    GradedMetrics,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class BetaPosterior:
    """The Beta(`alpha`, `beta`) posterior distribution over a win
    probability, after conjugate Bayesian updating (`probability.
    bayesian`) on a set of resolved (win/loss) observations. `alpha`/
    `beta` are always `>= ` the prior's own values — this object never
    represents anything other than "the prior, updated by exactly the
    evidence it was given" (no fitting, no optimisation)."""

    alpha: Decimal
    beta: Decimal

    def __post_init__(self) -> None:
        if self.alpha <= 0 or self.beta <= 0:
            raise ValueError(
                f"alpha/beta must both be strictly positive, got "
                f"alpha={self.alpha!r}, beta={self.beta!r}"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class ConfidenceInterval:
    """A two-sided interval around a probability point estimate.
    `lower <= upper`, both within `[0, 1]` — see `probability.confidence`
    for how it is derived (a normal approximation to the Beta posterior,
    disclosed, not an exact Beta quantile)."""

    lower: Decimal
    upper: Decimal
    confidence_level: Decimal

    def __post_init__(self) -> None:
        if not (Decimal(0) <= self.lower <= self.upper <= Decimal(1)):
            raise ValueError(
                f"require 0 <= lower <= upper <= 1, got lower={self.lower!r}, "
                f"upper={self.upper!r}"
            )
        if not (Decimal(0) < self.confidence_level < Decimal(1)):
            raise ValueError(
                f"confidence_level must be within (0, 1), got "
                f"{self.confidence_level!r}"
            )

    @property
    def width(self) -> Decimal:
        return self.upper - self.lower


@dataclass(frozen=True, slots=True, kw_only=True)
class DataFreshness:
    """ "Data Freshness" (Milestone 18 EVIDENCE RULES) — the recorded-time
    span the estimate is actually built from, derived from
    `EdgeObservation.recorded_at` alone (never a fabricated staleness
    score). `None` fields when the group has zero observations."""

    earliest_recorded_at: datetime | None
    latest_recorded_at: datetime | None
    span_days: Decimal | None


@dataclass(frozen=True, slots=True, kw_only=True)
class ProbabilityEstimate:
    """The engine's single output shape (`probability.engine.
    estimate_probability`) — every field the task brief's ENGINE
    REQUIREMENTS/EVIDENCE RULES sections name, assembled from data
    `edge` already computed, plus this module's own Bayesian win/loss
    probability and confidence interval.

    **Never-fabricate rule**: `win_probability`, `loss_probability`,
    and `confidence_interval` are `None` whenever `resolved_count` is
    below `probability.validation.MIN_SAMPLE_SIZE_FOR_PROBABILITY` —
    the task brief's own "Only combinations with statistically
    sufficient evidence may produce probabilities... Never fabricate
    values" applied literally: not merely flagged, genuinely absent.
    `edge_metrics`/`calibration` themselves keep `edge`'s own looser
    convention (computed-but-flagged below their own thresholds) since
    those are `edge`'s objects, reused unchanged, not this module's own
    output contract.
    """

    sample_count: int
    resolved_count: int
    edge_metrics: EdgeMetrics
    graded_metrics: GradedMetrics
    calibration: CalibrationReport
    posterior: BetaPosterior | None
    win_probability: Decimal | None
    loss_probability: Decimal | None
    confidence_interval: ConfidenceInterval | None
    evidence_grade: EvidenceStatus
    calibration_status: EvidenceStatus
    data_freshness: DataFreshness

    @property
    def expected_r_multiple(self) -> Decimal | None:
        """ "Expected R Multiple" — `edge_metrics.expectancy`, the single
        source of truth (never re-derived)."""
        return self.edge_metrics.expectancy

    @property
    def expected_drawdown(self) -> Decimal | None:
        """ "Expected Drawdown" — the historical maximum drawdown
        actually observed (`edge_metrics.max_drawdown`). **Disclosed
        limitation**: this is not a simulated/projected future
        drawdown distribution — computing one would require seeded
        Monte Carlo resampling (`research.robustness` does this
        elsewhere in the platform), which the task brief's own "No
        probabilistic randomness" rule forbids inside this module.
        The only deterministic drawdown figure available without
        randomness is the one path actually observed."""
        return self.edge_metrics.max_drawdown

    @property
    def expected_profit_factor(self) -> Decimal | None:
        return self.edge_metrics.profit_factor

    @property
    def expected_payoff_ratio(self) -> Decimal | None:
        return self.edge_metrics.payoff_ratio

    @property
    def calibration_error(self) -> Decimal | None:
        return self.calibration.calibration_error


@dataclass(frozen=True, slots=True, kw_only=True)
class GroupedProbability:
    """One conditional slice of a `probability.reports` dependency
    report — mirrors `edge.reports.GroupedEdgeMetrics` exactly, applied
    to a `ProbabilityEstimate` instead of an `EdgeMetrics`."""

    group_label: str
    estimate: ProbabilityEstimate


@dataclass(frozen=True, slots=True, kw_only=True)
class RankedGroup:
    """One entry in a `probability.reports` ranking output — the same
    `GroupedProbability` plus the exact value it was ranked by, so a
    reader never has to guess which field a ranking used."""

    group_label: str
    estimate: ProbabilityEstimate
    rank_value: Decimal | None
