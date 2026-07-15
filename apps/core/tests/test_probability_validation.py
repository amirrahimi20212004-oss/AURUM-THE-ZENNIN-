"""`probability.validation` tests. Pure functions — no database required."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.edge import EdgeObservation
from aurum_core.probability.validation import (
    MIN_SAMPLE_SIZE_FOR_PROBABILITY,
    count_resolved_binary_observations,
    evaluate_probability_evidence_grade,
    meets_minimum_sample,
)

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _obs(*, index: int, outcome: str) -> EdgeObservation:
    r_multiple = {
        "win": Decimal("1"),
        "loss": Decimal("-1"),
        "breakeven": Decimal("0"),
    }.get(outcome)
    return EdgeObservation(
        observation_id=f"obs-{index}",
        source_reference=f"src-{index}",
        recorded_at=_T0 + timedelta(minutes=index),
        strategy_id="s",
        setup_type="t",
        direction="long",
        session="london",
        entry_time=_T0 + timedelta(minutes=index),
        day_of_week=1,
        time_of_day_seconds=0,
        outcome=outcome,  # type: ignore[arg-type]
        r_multiple=r_multiple,
    )


def _series(outcomes: list[str]) -> list[EdgeObservation]:
    return [_obs(index=i, outcome=o) for i, o in enumerate(outcomes)]


def test_min_sample_size_for_probability_matches_edge_convention() -> None:
    assert MIN_SAMPLE_SIZE_FOR_PROBABILITY == 30


def test_meets_minimum_sample_boundary() -> None:
    assert meets_minimum_sample(29) is False
    assert meets_minimum_sample(30) is True
    assert meets_minimum_sample(31) is True


def test_meets_minimum_sample_honours_custom_threshold() -> None:
    assert meets_minimum_sample(5, min_sample_size=5) is True
    assert meets_minimum_sample(4, min_sample_size=5) is False


def test_count_resolved_binary_observations_excludes_breakeven_and_unresolved() -> None:
    observations = _series(["win", "loss", "breakeven", "unresolved", "win"])
    assert count_resolved_binary_observations(observations) == 3


def test_count_resolved_binary_observations_on_empty_list() -> None:
    assert count_resolved_binary_observations([]) == 0


def test_evaluate_probability_evidence_grade_insufficient_sample() -> None:
    grade = evaluate_probability_evidence_grade(
        resolved_count=10, win_probability=Decimal("0.6")
    )
    assert grade == "INSUFFICIENT_SAMPLE"


def test_evaluate_probability_evidence_grade_supported() -> None:
    grade = evaluate_probability_evidence_grade(
        resolved_count=30, win_probability=Decimal("0.6")
    )
    assert grade == "SUPPORTED"


def test_evaluate_probability_evidence_grade_unsupported_when_value_is_none() -> None:
    grade = evaluate_probability_evidence_grade(resolved_count=30, win_probability=None)
    assert grade == "UNSUPPORTED"
