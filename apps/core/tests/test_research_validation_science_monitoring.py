"""`research.validation_science.monitoring` tests. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from aurum_core.common.rng import SeededRng
from aurum_core.research.db import session_scope
from aurum_core.research.validation_science import monitoring
from aurum_core.research.validation_science.bias import KNOWN_BIAS_TYPES
from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.generation import register_validation_study
from aurum_core.research.validation_science.models import ValidationScoreRow

_NOW = datetime.now(UTC)
D = Decimal
_STRONG_RETURNS = tuple(
    D(v) for v in ["1", "0.8", "1.2", "0.9", "1.1", "1.0", "0.95", "1.05"]
)


def _id(prefix: str = "mon-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _strong_evidence(**overrides: object) -> ValidationEvidenceInput:
    base: dict[str, object] = {
        "in_sample_returns": _STRONG_RETURNS,
        "out_of_sample_returns": _STRONG_RETURNS,
        "walk_forward_start": _NOW - timedelta(days=365),
        "walk_forward_end": _NOW,
    }
    base.update(overrides)
    return ValidationEvidenceInput(**base)  # type: ignore[arg-type]


_VALIDATED = register_validation_study(
    target_type="hypothesis",
    target_id=_id("mon-target"),
    evidence=_strong_evidence(),
    rng=SeededRng(seed=1),
    at=_NOW,
)
assert _VALIDATED.study.outcome == "validated"

_REJECTED = register_validation_study(
    target_type="hypothesis",
    target_id=_id("mon-target"),
    evidence=_strong_evidence(look_ahead_safe=False),
    rng=SeededRng(seed=1),
    at=_NOW,
)
assert _REJECTED.study.outcome == "rejected"

_CONDITIONAL = register_validation_study(
    target_type="hypothesis",
    target_id=_id("mon-target"),
    evidence=_strong_evidence(survivorship_safe=False),
    rng=SeededRng(seed=1),
    at=_NOW,
)
assert _CONDITIONAL.study.outcome == "conditionally_validated"


def test_compute_validation_count_is_nonnegative_and_reflects_at_least_created() -> (
    None
):
    count = monitoring.compute_validation_count()
    assert count >= 3


def test_compute_outcome_distribution_includes_known_outcomes() -> None:
    distribution = monitoring.compute_outcome_distribution()
    assert distribution.get("validated", 0) >= 1
    assert distribution.get("rejected", 0) >= 1
    assert distribution.get("conditionally_validated", 0) >= 1


def test_compute_outcome_distribution_exactly_partitions_the_total() -> None:
    distribution = monitoring.compute_outcome_distribution()
    assert sum(distribution.values()) == monitoring.compute_validation_count()


def test_compute_validation_pass_rate_never_exceeds_one() -> None:
    rate = monitoring.compute_validation_pass_rate()
    assert rate is not None
    assert D("0") <= rate <= D("1")


def test_compute_failure_rate_never_exceeds_one() -> None:
    rate = monitoring.compute_failure_rate()
    assert rate is not None
    assert D("0") <= rate <= D("1")


def test_compute_conditional_validation_rate_never_exceeds_one() -> None:
    rate = monitoring.compute_conditional_validation_rate()
    assert rate is not None
    assert D("0") <= rate <= D("1")


def test_three_named_rates_never_exceed_one_combined() -> None:
    """`[[aurum-test-isolation-pattern]]` Milestone 50 addendum: an
    out-of-vocabulary outcome inserted elsewhere in the shared DB (a
    deliberate raw-SQL schema-grants proof) contributes to `total` but
    not to any of the three named numerators, so the honest bound is
    `<=`, never `==`."""
    pass_rate = monitoring.compute_validation_pass_rate()
    conditional_rate = monitoring.compute_conditional_validation_rate()
    failure_rate = monitoring.compute_failure_rate()
    assert pass_rate is not None
    assert conditional_rate is not None
    assert failure_rate is not None
    assert pass_rate + conditional_rate + failure_rate <= D("1")


def test_compute_robustness_distribution_buckets_are_known() -> None:
    distribution = monitoring.compute_robustness_distribution()
    assert set(distribution.keys()) <= {"high", "medium", "low"}


def test_compute_robustness_distribution_total_matches_overall_score_count() -> None:
    with session_scope() as session:
        total = session.execute(
            select(func.count())
            .select_from(ValidationScoreRow)
            .where(ValidationScoreRow.dimension_type == "overall")
        ).scalar_one()
    distribution = monitoring.compute_robustness_distribution()
    assert sum(distribution.values()) == total


def test_compute_confidence_distribution_buckets_are_known() -> None:
    distribution = monitoring.compute_confidence_distribution()
    assert set(distribution.keys()) <= {"high", "medium", "low"}


def test_compute_confidence_distribution_total_matches_study_count() -> None:
    distribution = monitoring.compute_confidence_distribution()
    assert sum(distribution.values()) == monitoring.compute_validation_count()


def test_compute_bias_detection_frequency_covers_known_bias_types() -> None:
    frequencies = monitoring.compute_bias_detection_frequency()
    assert set(frequencies.keys()) <= KNOWN_BIAS_TYPES


def test_compute_bias_detection_frequency_values_are_fractions() -> None:
    frequencies = monitoring.compute_bias_detection_frequency()
    assert all(D("0") <= v <= D("1") for v in frequencies.values())


def test_compute_bias_detection_frequency_look_ahead_bias_reflects_rejection() -> None:
    frequencies = monitoring.compute_bias_detection_frequency()
    assert frequencies.get("look_ahead_bias", D("0")) > D("0")


def test_compute_edge_decay_trend_raises_for_nonpositive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        monitoring.compute_edge_decay_trend(0)


def test_compute_edge_decay_trend_returns_at_most_limit_points() -> None:
    trend = monitoring.compute_edge_decay_trend(2)
    assert len(trend) <= 2


def test_compute_edge_decay_trend_chronological_order() -> None:
    trend = monitoring.compute_edge_decay_trend(50)
    timestamps = [point.created_at for point in trend]
    assert timestamps == sorted(timestamps)


def test_compute_edge_decay_trend_with_defined_decay_produces_the_expected_point() -> (
    None
):
    target_id = _id("mon-decay-target")
    result = register_validation_study(
        target_type="hypothesis",
        target_id=target_id,
        evidence=_strong_evidence(
            baseline_health_score=D("0.9"),
            current_health_score=D("0.5"),
            edge_age_days=30,
        ),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    trend = monitoring.compute_edge_decay_trend(1000)
    matching = [
        point
        for point in trend
        if point.validation_study_id == result.study.validation_study_id
    ]
    assert len(matching) == 1
    assert matching[0].decay_rate_per_day == (D("0.9") - D("0.5")) / D("30")


def test_compute_average_validation_age_returns_a_sane_value_or_none() -> None:
    """Uses a genuinely fresh `datetime.now(UTC)`, not the frozen
    module-level `_NOW` -- `_NOW` is frozen at pytest collection time,
    while every OTHER test file's own module-level fixtures (collected
    before any test body runs, `[[aurum-test-isolation-pattern]]`
    Milestone 49 addendum) may create studies with a later,
    execution-time `created_at`, which would otherwise make the age
    against `_NOW` negative."""
    result = monitoring.compute_average_validation_age(datetime.now(UTC))
    assert result is None or result >= D("0")


def test_compute_average_validation_age_nonnegative_for_far_future() -> None:
    far_future = datetime.now(UTC) + timedelta(days=3650)
    result = monitoring.compute_average_validation_age(far_future)
    assert result is not None
    assert result >= D("0")
