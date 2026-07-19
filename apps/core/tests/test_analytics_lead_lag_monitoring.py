"""`analytics.lead_lag.monitoring` tests. Requires a real Postgres with
migrations applied.
"""

import itertools
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.analytics.lead_lag.lifecycle import LeadLagLifecycleError
from aurum_core.analytics.lead_lag.monitoring import (
    archive_lead_lag_analysis,
    compute_lag_evolution,
    compute_lead_lag_stability,
)
from aurum_core.analytics.lead_lag.repository import (
    assemble_lead_lag_analysis,
    insert_lead_lag_analysis,
    insert_lead_lag_result,
)

_NOW = datetime.now(UTC)
D = Decimal
_next_offset = itertools.count()


def _id() -> str:
    return f"an-ll-mon-test-{uuid4().hex[:12]}"


def _insert_analysis(lead_lag_analysis_id: str) -> None:
    insert_lead_lag_analysis(
        lead_lag_analysis_id=lead_lag_analysis_id,
        analysis_id="parent-an-1",
        lead_lag_method="cross_correlation",
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        created_at=_NOW,
    )


def _insert_result(
    lead_lag_analysis_id: str, best_lag: int, correlation_at_best_lag: Decimal
) -> datetime:
    """Each call gets a strictly increasing `created_at` -- ties on the
    ORDER BY column have no defined relative order in Postgres without
    a secondary sort key, so tests asserting chronological order need
    genuinely distinct timestamps, not a single frozen `_NOW` reused
    across every insert. Returns the timestamp actually used so callers
    can assert against it directly."""
    created_at = _NOW + timedelta(seconds=next(_next_offset))
    insert_lead_lag_result(
        lead_lag_result_id=_id(),
        lead_lag_analysis_id=lead_lag_analysis_id,
        analysis_method="cross_correlation",
        lead_asset="ref-a",
        lag_asset="ref-b",
        best_lag=best_lag,
        correlation_at_best_lag=correlation_at_best_lag,
        p_value=D("0.01"),
        sample_size=20,
        confidence_interval_lower=D("0.2"),
        confidence_interval_upper=D("0.8"),
        confidence_level=D("0.95"),
        analysis_version="1.0.0",
        execution_reference="exe-1",
        created_at=created_at,
    )
    return created_at


# --- archive_lead_lag_analysis -------------------------------------------------


def test_archive_lead_lag_analysis_legal_from_pending() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id)
    updated = archive_lead_lag_analysis(
        lead_lag_analysis_id=lead_lag_analysis_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"


def test_archive_lead_lag_analysis_raises_when_already_archived() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id)
    archive_lead_lag_analysis(
        lead_lag_analysis_id=lead_lag_analysis_id, at=_NOW, reason="first"
    )
    with pytest.raises(LeadLagLifecycleError):
        archive_lead_lag_analysis(
            lead_lag_analysis_id=lead_lag_analysis_id, at=_NOW, reason="second"
        )


def test_archive_lead_lag_analysis_rejects_blank_reason() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id)
    with pytest.raises(ValueError, match="reason"):
        archive_lead_lag_analysis(
            lead_lag_analysis_id=lead_lag_analysis_id, at=_NOW, reason=" "
        )


def test_archive_lead_lag_analysis_updates_status_visibly() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id)
    archive_lead_lag_analysis(
        lead_lag_analysis_id=lead_lag_analysis_id, at=_NOW, reason="done"
    )
    assert assemble_lead_lag_analysis(lead_lag_analysis_id).status == "archived"


def test_archive_lead_lag_analysis_raises_when_missing() -> None:
    with pytest.raises(LookupError):
        archive_lead_lag_analysis(
            lead_lag_analysis_id=_id(), at=_NOW, reason="does not exist"
        )


# --- compute_lead_lag_stability -------------------------------------------------


def test_compute_lead_lag_stability_none_with_fewer_than_two_results() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id)
    assert compute_lead_lag_stability(lead_lag_analysis_id) is None


def test_compute_lead_lag_stability_none_with_exactly_one_result() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id)
    _insert_result(lead_lag_analysis_id, 3, D("0.5"))
    assert compute_lead_lag_stability(lead_lag_analysis_id) is None


def test_compute_lead_lag_stability_bounded_between_zero_and_one() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id)
    _insert_result(lead_lag_analysis_id, 3, D("0.5"))
    _insert_result(lead_lag_analysis_id, 3, D("0.6"))
    stability = compute_lead_lag_stability(lead_lag_analysis_id)
    assert stability is not None
    assert D(0) < stability <= D(1)


def test_compute_lead_lag_stability_higher_for_consistent_coefficients() -> None:
    stable_id = _id()
    _insert_analysis(stable_id)
    _insert_result(stable_id, 3, D("0.50"))
    _insert_result(stable_id, 3, D("0.51"))

    unstable_id = _id()
    _insert_analysis(unstable_id)
    _insert_result(unstable_id, 3, D("0.10"))
    _insert_result(unstable_id, -2, D("0.90"))

    stable_score = compute_lead_lag_stability(stable_id)
    unstable_score = compute_lead_lag_stability(unstable_id)
    assert stable_score is not None
    assert unstable_score is not None
    assert stable_score > unstable_score


def test_compute_lead_lag_stability_returns_one_for_identical_coefficients() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id)
    _insert_result(lead_lag_analysis_id, 3, D("0.5"))
    _insert_result(lead_lag_analysis_id, 3, D("0.5"))
    stability = compute_lead_lag_stability(lead_lag_analysis_id)
    assert stability == D(1)


def test_compute_lead_lag_stability_none_for_missing_analysis() -> None:
    """`list_historical_lead_lag_results` does not itself validate
    existence -- an unknown `lead_lag_analysis_id` simply has no
    recorded results, so stability is `None` rather than a
    `LookupError`."""
    assert compute_lead_lag_stability(_id()) is None


# --- compute_lag_evolution -------------------------------------------------


def test_compute_lag_evolution_empty_when_no_results() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id)
    assert compute_lag_evolution(lead_lag_analysis_id) == ()


def test_compute_lag_evolution_orders_chronologically() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id)
    _insert_result(lead_lag_analysis_id, 2, D("0.3"))
    _insert_result(lead_lag_analysis_id, 5, D("0.7"))
    evolution = compute_lag_evolution(lead_lag_analysis_id)
    assert len(evolution) == 2
    assert evolution[0][0] == 2
    assert evolution[1][0] == 5


def test_compute_lag_evolution_pairs_lag_with_timestamp() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id)
    recorded_at = _insert_result(lead_lag_analysis_id, 4, D("0.42"))
    evolution = compute_lag_evolution(lead_lag_analysis_id)
    assert evolution[0][0] == 4
    assert evolution[0][1] == recorded_at


def test_compute_lag_evolution_tracks_three_runs() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id)
    _insert_result(lead_lag_analysis_id, 1, D("0.1"))
    _insert_result(lead_lag_analysis_id, 2, D("0.2"))
    _insert_result(lead_lag_analysis_id, 3, D("0.3"))
    evolution = compute_lag_evolution(lead_lag_analysis_id)
    assert [lag for lag, _ in evolution] == [1, 2, 3]


def test_compute_lag_evolution_supports_negative_lags() -> None:
    lead_lag_analysis_id = _id()
    _insert_analysis(lead_lag_analysis_id)
    _insert_result(lead_lag_analysis_id, -3, D("0.4"))
    evolution = compute_lag_evolution(lead_lag_analysis_id)
    assert evolution[0][0] == -3
