"""Validation-science monitoring queries (`docs/69` §15, ADR-0053). All
queries here read already-persisted `ValidationStudy`/`ValidationScore`/
`ValidationEvidence`/`ValidationEventRow` rows -- no new statistics, no
ML, no optimisation, purely deterministic aggregation. Whole-history
aggregates delegate to a direct SQL `COUNT`/`AVG`/`GROUP BY`/column-select
rather than an in-Python scan over every study's own full event-log
status resolution -- the same proactive Milestone 47 performance
discipline `risk_governance.monitoring`/`decision_authorization
.monitoring` already established, extended here: queries that would
otherwise need `status` (which is event-sourced, not a column) instead
filter on the immutable `outcome` column wherever that is an honest
substitute, exactly as `decision_authorization.monitoring
.compute_outcome_distribution` already does.

Three named rates (`Validation Pass Rate`, a natural `Conditional
Validation Rate`, `Failure Rate`) are never asserted to sum to exactly
`1` -- `[[aurum-test-isolation-pattern]]`'s own Milestone 50 addendum:
an out-of-vocabulary `outcome` string inserted by a deliberate raw-SQL
proof test elsewhere in this test suite counts toward every rate's own
`total` denominator but none of the three named numerators.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select

from aurum_core.research.db import session_scope
from aurum_core.research.validation_science.bias import KNOWN_BIAS_TYPES
from aurum_core.research.validation_science.models import (
    ValidationEvidenceRow,
    ValidationScoreRow,
    ValidationStudyRow,
)

_CURRENT_OUTCOMES: frozenset[str] = frozenset({"validated", "conditionally_validated"})
"""Studies whose own outcome still represents an actively-relied-upon
verdict -- used by `compute_average_validation_age`, deliberately
excluding `rejected` (never relied upon) via the `outcome` column
directly, never the event-sourced `status`."""


def compute_validation_count() -> int:
    """A direct `COUNT(*)` -- mirrors `decision_authorization.monitoring
    .compute_decision_count`'s identical precedent."""
    with session_scope() as session:
        return session.execute(
            select(func.count()).select_from(ValidationStudyRow)
        ).scalar_one()


def compute_outcome_distribution() -> dict[str, int]:
    """`docs/69` §15: count of validation studies ever created per
    `outcome`."""
    with session_scope() as session:
        rows = session.execute(
            select(ValidationStudyRow.outcome, func.count()).group_by(
                ValidationStudyRow.outcome
            )
        ).all()
    return {row[0]: row[1] for row in rows}


def _outcome_rate(outcome: str) -> Decimal | None:
    with session_scope() as session:
        total = session.execute(
            select(func.count()).select_from(ValidationStudyRow)
        ).scalar_one()
        if total == 0:
            return None
        matching = session.execute(
            select(func.count())
            .select_from(ValidationStudyRow)
            .where(ValidationStudyRow.outcome == outcome)
        ).scalar_one()
    return Decimal(matching) / Decimal(total)


def compute_validation_pass_rate() -> Decimal | None:
    """`docs/69` §15: "Validation Pass Rate" -- fraction of all studies
    ever created with outcome `"validated"`. `None` if no study has ever
    been created."""
    return _outcome_rate("validated")


def compute_conditional_validation_rate() -> Decimal | None:
    """Natural complement of `compute_validation_pass_rate`/
    `compute_failure_rate` -- fraction with outcome
    `"conditionally_validated"`."""
    return _outcome_rate("conditionally_validated")


def compute_failure_rate() -> Decimal | None:
    """`docs/69` §15: "Failure Rate" -- fraction of all studies ever
    created with outcome `"rejected"`."""
    return _outcome_rate("rejected")


def _score_bucket(value: Decimal) -> str:
    """Closed-form step function -- never a subjective judgement,
    mirrors `risk_governance.constraints._severity_for_ratio`'s/
    `decision_authorization.monitoring._confidence_bucket`'s identical
    bucketing discipline."""
    if value >= Decimal("0.80"):
        return "high"
    if value >= Decimal("0.50"):
        return "medium"
    return "low"


def compute_robustness_distribution() -> dict[str, int]:
    """`docs/69` §15: "Robustness Distribution" -- count of studies ever
    created, bucketed by their own `"overall"` `ValidationScore`. A
    single direct column select, never a full per-row status
    resolution."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ValidationScoreRow.value).where(
                    ValidationScoreRow.dimension_type == "overall"
                )
            )
            .scalars()
            .all()
        )
    counts: dict[str, int] = {}
    for value in rows:
        bucket = _score_bucket(value)
        counts[bucket] = counts.get(bucket, 0) + 1
    return counts


def compute_confidence_distribution() -> dict[str, int]:
    """`docs/69` §15: "Confidence Distribution" -- count of studies ever
    created, bucketed by their own `overall_validation_score`."""
    with session_scope() as session:
        rows = (
            session.execute(select(ValidationStudyRow.overall_validation_score))
            .scalars()
            .all()
        )
    counts: dict[str, int] = {}
    for value in rows:
        bucket = _score_bucket(value)
        counts[bucket] = counts.get(bucket, 0) + 1
    return counts


def compute_bias_detection_frequency() -> dict[str, Decimal]:
    """`docs/69` §15: "Bias Detection Frequency" -- for each of the
    seven named bias types, the fraction of `ValidationEvidence` rows of
    that `evidence_type` (within `category == "bias"`) that were
    recorded `detected == True`. A bias type with zero rows ever
    recorded (should never happen given `bias.detect_all_biases`'s own
    fixed seven-finding contract, but this function does not assume its
    caller used that helper) is honestly omitted, never a fabricated
    `0`."""
    frequencies: dict[str, Decimal] = {}
    with session_scope() as session:
        for bias_type in sorted(KNOWN_BIAS_TYPES):
            total = session.execute(
                select(func.count())
                .select_from(ValidationEvidenceRow)
                .where(
                    ValidationEvidenceRow.category == "bias",
                    ValidationEvidenceRow.evidence_type == bias_type,
                )
            ).scalar_one()
            if total == 0:
                continue
            detected = session.execute(
                select(func.count())
                .select_from(ValidationEvidenceRow)
                .where(
                    ValidationEvidenceRow.category == "bias",
                    ValidationEvidenceRow.evidence_type == bias_type,
                    ValidationEvidenceRow.detected.is_(True),
                )
            ).scalar_one()
            frequencies[bias_type] = Decimal(detected) / Decimal(total)
    return frequencies


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeDecayTrendPoint:
    validation_study_id: str
    created_at: datetime
    decay_rate_per_day: Decimal


def compute_edge_decay_trend(limit: int) -> tuple[EdgeDecayTrendPoint, ...]:
    """`docs/69` §15: "Edge Decay Trend" -- the `limit` most recent
    `edge_decay_estimation` scientific-test findings with a defined
    value, chronological (oldest of the selected window first)."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    with session_scope() as session:
        rows = session.execute(
            select(
                ValidationEvidenceRow.validation_study_id,
                ValidationEvidenceRow.created_at,
                ValidationEvidenceRow.value,
            )
            .where(
                ValidationEvidenceRow.category == "scientific_test",
                ValidationEvidenceRow.evidence_type == "edge_decay_estimation",
                ValidationEvidenceRow.value.is_not(None),
            )
            .order_by(ValidationEvidenceRow.created_at.desc())
            .limit(limit)
        ).all()
    points = [
        EdgeDecayTrendPoint(
            validation_study_id=row[0], created_at=row[1], decay_rate_per_day=row[2]
        )
        for row in rows
    ]
    points.reverse()
    return tuple(points)


def compute_average_validation_age(as_of: datetime) -> Decimal | None:
    """`docs/69` §15: "Validation Age" -- mean age, in whole days, of
    every currently-relied-upon study (`outcome` in `_CURRENT_OUTCOMES`
    -- `rejected` studies are never relied upon, so are excluded).
    `None` if none exist. Ages are computed via `timedelta.days` (an
    exact integer), never `total_seconds()` (a float), per ADR-0003/
    ADR-0010."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ValidationStudyRow.created_at).where(
                    ValidationStudyRow.outcome.in_(_CURRENT_OUTCOMES)
                )
            )
            .scalars()
            .all()
        )
    if not rows:
        return None
    ages = [Decimal((as_of - created_at).days) for created_at in rows]
    return sum(ages, Decimal(0)) / Decimal(len(ages))
