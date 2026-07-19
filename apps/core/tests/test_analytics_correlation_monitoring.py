"""`analytics.correlation.monitoring` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.analytics.correlation.lifecycle import CorrelationLifecycleError
from aurum_core.analytics.correlation.monitoring import (
    archive_correlation_analysis,
    compute_coefficient_evolution,
    compute_correlation_stability,
)
from aurum_core.analytics.correlation.repository import (
    assemble_correlation_analysis,
    insert_correlation_analysis,
    insert_correlation_result,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id() -> str:
    return f"an-corr-mon-test-{uuid4().hex[:12]}"


def _insert_analysis(correlation_analysis_id: str) -> None:
    insert_correlation_analysis(
        correlation_analysis_id=correlation_analysis_id,
        analysis_id="parent-an-1",
        correlation_method="pearson",
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        created_at=_NOW,
    )


def _insert_result(correlation_analysis_id: str, coefficient: Decimal) -> None:
    insert_correlation_result(
        correlation_result_id=_id(),
        correlation_analysis_id=correlation_analysis_id,
        correlation_method="pearson",
        correlation_coefficient=coefficient,
        p_value=D("0.05"),
        sample_size=10,
        confidence_interval_lower=D("0.2"),
        confidence_interval_upper=D("0.8"),
        confidence_level=D("0.95"),
        analysis_version="1.0.0",
        execution_reference="exe-1",
        created_at=_NOW,
    )


# --- archive_correlation_analysis -------------------------------------------------


def test_archive_correlation_analysis_legal_from_pending() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id)
    updated = archive_correlation_analysis(
        correlation_analysis_id=correlation_analysis_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"


def test_archive_correlation_analysis_raises_when_already_archived() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id)
    archive_correlation_analysis(
        correlation_analysis_id=correlation_analysis_id, at=_NOW, reason="first"
    )
    with pytest.raises(CorrelationLifecycleError):
        archive_correlation_analysis(
            correlation_analysis_id=correlation_analysis_id, at=_NOW, reason="second"
        )


def test_archive_correlation_analysis_rejects_blank_reason() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id)
    with pytest.raises(ValueError, match="reason"):
        archive_correlation_analysis(
            correlation_analysis_id=correlation_analysis_id, at=_NOW, reason=" "
        )


def test_archive_correlation_analysis_updates_status_visibly() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id)
    archive_correlation_analysis(
        correlation_analysis_id=correlation_analysis_id, at=_NOW, reason="done"
    )
    assert assemble_correlation_analysis(correlation_analysis_id).status == "archived"


# --- compute_correlation_stability -------------------------------------------------


def test_compute_correlation_stability_none_with_fewer_than_two_results() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id)
    assert compute_correlation_stability(correlation_analysis_id) is None


def test_compute_correlation_stability_none_with_exactly_one_result() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id)
    _insert_result(correlation_analysis_id, D("0.5"))
    assert compute_correlation_stability(correlation_analysis_id) is None


def test_compute_correlation_stability_bounded_between_zero_and_one() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id)
    _insert_result(correlation_analysis_id, D("0.5"))
    _insert_result(correlation_analysis_id, D("0.6"))
    stability = compute_correlation_stability(correlation_analysis_id)
    assert stability is not None
    assert D(0) < stability <= D(1)


def test_compute_correlation_stability_higher_for_consistent_coefficients() -> None:
    """Two nearly-identical coefficients should report higher stability
    than two wildly different ones."""
    stable_id = _id()
    _insert_analysis(stable_id)
    _insert_result(stable_id, D("0.50"))
    _insert_result(stable_id, D("0.51"))

    unstable_id = _id()
    _insert_analysis(unstable_id)
    _insert_result(unstable_id, D("0.10"))
    _insert_result(unstable_id, D("0.90"))

    stable_score = compute_correlation_stability(stable_id)
    unstable_score = compute_correlation_stability(unstable_id)
    assert stable_score is not None
    assert unstable_score is not None
    assert stable_score > unstable_score


# --- compute_coefficient_evolution -------------------------------------------------


def test_compute_coefficient_evolution_empty_when_no_results() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id)
    assert compute_coefficient_evolution(correlation_analysis_id) == ()


def test_compute_coefficient_evolution_orders_chronologically() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id)
    _insert_result(correlation_analysis_id, D("0.3"))
    _insert_result(correlation_analysis_id, D("0.7"))
    evolution = compute_coefficient_evolution(correlation_analysis_id)
    assert len(evolution) == 2
    assert evolution[0][0] == D("0.3")
    assert evolution[1][0] == D("0.7")


def test_compute_coefficient_evolution_pairs_coefficient_with_timestamp() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id)
    _insert_result(correlation_analysis_id, D("0.42"))
    evolution = compute_coefficient_evolution(correlation_analysis_id)
    assert evolution[0][0] == D("0.42")
    assert evolution[0][1] == _NOW


def test_compute_coefficient_evolution_tracks_three_runs() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id)
    _insert_result(correlation_analysis_id, D("0.1"))
    _insert_result(correlation_analysis_id, D("0.2"))
    _insert_result(correlation_analysis_id, D("0.3"))
    evolution = compute_coefficient_evolution(correlation_analysis_id)
    assert [c for c, _ in evolution] == [D("0.1"), D("0.2"), D("0.3")]


def test_compute_correlation_stability_returns_one_for_identical_coefficients() -> None:
    correlation_analysis_id = _id()
    _insert_analysis(correlation_analysis_id)
    _insert_result(correlation_analysis_id, D("0.5"))
    _insert_result(correlation_analysis_id, D("0.5"))
    stability = compute_correlation_stability(correlation_analysis_id)
    assert stability == D(1)


def test_archive_correlation_analysis_raises_when_correlation_analysis_missing() -> (
    None
):
    with pytest.raises(LookupError):
        archive_correlation_analysis(
            correlation_analysis_id=_id(), at=_NOW, reason="does not exist"
        )


def test_compute_correlation_stability_none_for_missing_correlation_analysis() -> None:
    """`list_historical_correlation_results` does not itself validate
    existence -- an unknown `correlation_analysis_id` simply has no
    recorded results, so stability is `None` rather than a
    `LookupError`."""
    assert compute_correlation_stability(_id()) is None
