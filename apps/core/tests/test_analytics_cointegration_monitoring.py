"""`analytics.cointegration.monitoring` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.analytics.cointegration.lifecycle import CointegrationLifecycleError
from aurum_core.analytics.cointegration.monitoring import (
    CointegrationPersistence,
    archive_cointegration_analysis,
    compute_cointegration_persistence,
    compute_cointegration_stability,
    compute_result_evolution,
)
from aurum_core.analytics.cointegration.repository import (
    assemble_cointegration_analysis,
    insert_cointegration_analysis,
    insert_cointegration_result,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id() -> str:
    return f"an-coint-mon-test-{uuid4().hex[:12]}"


def _insert_analysis(cointegration_analysis_id: str) -> None:
    insert_cointegration_analysis(
        cointegration_analysis_id=cointegration_analysis_id,
        analysis_id="parent-an-1",
        cointegration_method="engle_granger",
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        created_at=_NOW,
    )


def _insert_result(
    cointegration_analysis_id: str,
    test_statistic: Decimal,
    *,
    cointegration_detected: bool = True,
) -> None:
    insert_cointegration_result(
        cointegration_result_id=_id(),
        cointegration_analysis_id=cointegration_analysis_id,
        test_method="engle_granger",
        test_statistic=test_statistic,
        p_value=D("0.01"),
        critical_value_1pct=D("-3.5"),
        critical_value_5pct=D("-3.0"),
        critical_value_10pct=D("-2.7"),
        cointegration_detected=cointegration_detected,
        confidence_interval_lower=D("1.5"),
        confidence_interval_upper=D("2.5"),
        confidence_level=D("0.95"),
        sample_size=20,
        analysis_version="1.0.0",
        execution_reference="exe-1",
        created_at=_NOW,
    )


# --- archive_cointegration_analysis -------------------------------------------------


def test_archive_cointegration_analysis_legal_from_pending() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id)
    updated = archive_cointegration_analysis(
        cointegration_analysis_id=cointegration_analysis_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"


def test_archive_cointegration_analysis_raises_when_already_archived() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id)
    archive_cointegration_analysis(
        cointegration_analysis_id=cointegration_analysis_id, at=_NOW, reason="first"
    )
    with pytest.raises(CointegrationLifecycleError):
        archive_cointegration_analysis(
            cointegration_analysis_id=cointegration_analysis_id,
            at=_NOW,
            reason="second",
        )


def test_archive_cointegration_analysis_rejects_blank_reason() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id)
    with pytest.raises(ValueError, match="reason"):
        archive_cointegration_analysis(
            cointegration_analysis_id=cointegration_analysis_id, at=_NOW, reason=" "
        )


def test_archive_cointegration_analysis_updates_status_visibly() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id)
    archive_cointegration_analysis(
        cointegration_analysis_id=cointegration_analysis_id, at=_NOW, reason="done"
    )
    assert (
        assemble_cointegration_analysis(cointegration_analysis_id).status == "archived"
    )


def test_archive_cointegration_analysis_raises_when_missing() -> None:
    with pytest.raises(LookupError):
        archive_cointegration_analysis(
            cointegration_analysis_id=_id(), at=_NOW, reason="does not exist"
        )


# --- compute_cointegration_stability -------------------------------------------------


def test_compute_cointegration_stability_none_with_fewer_than_two_results() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id)
    assert compute_cointegration_stability(cointegration_analysis_id) is None


def test_compute_cointegration_stability_none_with_exactly_one_result() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id)
    _insert_result(cointegration_analysis_id, D("-5.0"))
    assert compute_cointegration_stability(cointegration_analysis_id) is None


def test_compute_cointegration_stability_bounded_between_zero_and_one() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id)
    _insert_result(cointegration_analysis_id, D("-5.0"))
    _insert_result(cointegration_analysis_id, D("-5.5"))
    stability = compute_cointegration_stability(cointegration_analysis_id)
    assert stability is not None
    assert D(0) < stability <= D(1)


def test_compute_cointegration_stability_higher_for_consistent_statistics() -> None:
    stable_id = _id()
    _insert_analysis(stable_id)
    _insert_result(stable_id, D("-5.0"))
    _insert_result(stable_id, D("-5.1"))

    unstable_id = _id()
    _insert_analysis(unstable_id)
    _insert_result(unstable_id, D("-1.0"))
    _insert_result(unstable_id, D("-9.0"))

    stable_score = compute_cointegration_stability(stable_id)
    unstable_score = compute_cointegration_stability(unstable_id)
    assert stable_score is not None
    assert unstable_score is not None
    assert stable_score > unstable_score


def test_compute_cointegration_stability_returns_one_for_identical_statistics() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id)
    _insert_result(cointegration_analysis_id, D("-5.0"))
    _insert_result(cointegration_analysis_id, D("-5.0"))
    stability = compute_cointegration_stability(cointegration_analysis_id)
    assert stability == D(1)


def test_compute_cointegration_stability_none_for_missing_analysis() -> None:
    """`list_historical_cointegration_results` does not itself validate
    existence -- an unknown `cointegration_analysis_id` simply has no
    recorded results, so stability is `None` rather than a
    `LookupError`."""
    assert compute_cointegration_stability(_id()) is None


# --- compute_result_evolution -------------------------------------------------


def test_compute_result_evolution_empty_when_no_results() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id)
    assert compute_result_evolution(cointegration_analysis_id) == ()


def test_compute_result_evolution_orders_chronologically() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id)
    _insert_result(cointegration_analysis_id, D("-3.0"))
    _insert_result(cointegration_analysis_id, D("-7.0"))
    evolution = compute_result_evolution(cointegration_analysis_id)
    assert len(evolution) == 2
    assert evolution[0][0] == D("-3.0")
    assert evolution[1][0] == D("-7.0")


def test_compute_result_evolution_pairs_statistic_with_timestamp() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id)
    _insert_result(cointegration_analysis_id, D("-4.2"))
    evolution = compute_result_evolution(cointegration_analysis_id)
    assert evolution[0][0] == D("-4.2")
    assert evolution[0][1] == _NOW


def test_compute_result_evolution_tracks_three_runs() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id)
    _insert_result(cointegration_analysis_id, D("-1.0"))
    _insert_result(cointegration_analysis_id, D("-2.0"))
    _insert_result(cointegration_analysis_id, D("-3.0"))
    evolution = compute_result_evolution(cointegration_analysis_id)
    assert [s for s, _ in evolution] == [D("-1.0"), D("-2.0"), D("-3.0")]


# --- compute_cointegration_persistence -------------------------------------------------


def test_compute_cointegration_persistence_zero_total_with_no_results() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id)
    persistence = compute_cointegration_persistence(cointegration_analysis_id)
    assert isinstance(persistence, CointegrationPersistence)
    assert persistence.total_count == 0
    assert persistence.detected_count == 0
    assert persistence.fraction is None


def test_compute_cointegration_persistence_all_detected() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id)
    _insert_result(cointegration_analysis_id, D("-5.0"), cointegration_detected=True)
    _insert_result(cointegration_analysis_id, D("-6.0"), cointegration_detected=True)
    persistence = compute_cointegration_persistence(cointegration_analysis_id)
    assert persistence.total_count == 2
    assert persistence.detected_count == 2
    assert persistence.fraction == D(1)


def test_compute_cointegration_persistence_none_detected() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id)
    _insert_result(cointegration_analysis_id, D("-0.5"), cointegration_detected=False)
    persistence = compute_cointegration_persistence(cointegration_analysis_id)
    assert persistence.total_count == 1
    assert persistence.detected_count == 0
    assert persistence.fraction == D(0)


def test_compute_cointegration_persistence_mixed_fraction() -> None:
    cointegration_analysis_id = _id()
    _insert_analysis(cointegration_analysis_id)
    _insert_result(cointegration_analysis_id, D("-5.0"), cointegration_detected=True)
    _insert_result(cointegration_analysis_id, D("-0.5"), cointegration_detected=False)
    _insert_result(cointegration_analysis_id, D("-6.0"), cointegration_detected=True)
    _insert_result(cointegration_analysis_id, D("-0.1"), cointegration_detected=False)
    persistence = compute_cointegration_persistence(cointegration_analysis_id)
    assert persistence.total_count == 4
    assert persistence.detected_count == 2
    assert persistence.fraction == D("0.5")
