"""`analytics.regime.monitoring` tests. Requires a real Postgres with
migrations applied.
"""

import itertools
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.analytics.regime.lifecycle import RegimeLifecycleError
from aurum_core.analytics.regime.monitoring import (
    RegimeStreak,
    archive_regime_analysis,
    compute_longest_regime_duration,
    compute_most_frequent_regime,
    compute_transition_frequency,
)
from aurum_core.analytics.regime.repository import (
    assemble_regime_analysis,
    insert_regime_analysis,
    insert_regime_history,
    insert_regime_result,
)

_NOW = datetime.now(UTC)
D = Decimal
_next_offset = itertools.count()


def _id() -> str:
    return f"an-regime-mon-test-{uuid4().hex[:12]}"


def _insert_analysis(regime_analysis_id: str) -> None:
    insert_regime_analysis(
        regime_analysis_id=regime_analysis_id,
        analysis_id="parent-an-1",
        regime_method="market_state_classification",
        dataset_reference="ref-a",
        created_at=_NOW,
    )


def _insert_result(regime_analysis_id: str, regime_classification: str) -> datetime:
    """Each call gets a strictly increasing `created_at` -- ties on the
    ORDER BY column have no defined relative order in Postgres without
    a secondary sort key (see [[aurum_test_isolation_pattern]] M42
    addendum)."""
    created_at = _NOW + timedelta(seconds=next(_next_offset))
    insert_regime_result(
        regime_result_id=_id(),
        regime_analysis_id=regime_analysis_id,
        analysis_method="market_state_classification",
        regime_classification=regime_classification,
        confidence=D("0.8"),
        transition_detected=False,
        transition_strength=D("0"),
        sample_size=20,
        analysis_version="1.0.0",
        execution_reference="exe-1",
        created_at=created_at,
    )
    return created_at


def _insert_history(
    regime_analysis_id: str,
    *,
    previous_classification: str,
    new_classification: str,
) -> None:
    insert_regime_history(
        history_id=_id(),
        regime_analysis_id=regime_analysis_id,
        previous_result_id=_id(),
        new_result_id=_id(),
        previous_regime_classification=previous_classification,
        new_regime_classification=new_classification,
        previous_confidence=D("0.7"),
        new_confidence=D("0.8"),
        superseded_at=_NOW + timedelta(seconds=next(_next_offset)),
    )


# --- archive_regime_analysis -------------------------------------------------


def test_archive_regime_analysis_legal_from_pending() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    updated = archive_regime_analysis(
        regime_analysis_id=regime_analysis_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"


def test_archive_regime_analysis_raises_when_already_archived() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    archive_regime_analysis(
        regime_analysis_id=regime_analysis_id, at=_NOW, reason="first"
    )
    with pytest.raises(RegimeLifecycleError):
        archive_regime_analysis(
            regime_analysis_id=regime_analysis_id, at=_NOW, reason="second"
        )


def test_archive_regime_analysis_rejects_blank_reason() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    with pytest.raises(ValueError, match="reason"):
        archive_regime_analysis(
            regime_analysis_id=regime_analysis_id, at=_NOW, reason=" "
        )


def test_archive_regime_analysis_updates_status_visibly() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    archive_regime_analysis(
        regime_analysis_id=regime_analysis_id, at=_NOW, reason="done"
    )
    assert assemble_regime_analysis(regime_analysis_id).status == "archived"


def test_archive_regime_analysis_raises_when_missing() -> None:
    with pytest.raises(LookupError):
        archive_regime_analysis(
            regime_analysis_id=_id(), at=_NOW, reason="does not exist"
        )


# --- compute_longest_regime_duration -------------------------------------------------


def test_compute_longest_regime_duration_none_when_no_results() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    assert compute_longest_regime_duration(regime_analysis_id) is None


def test_compute_longest_regime_duration_single_result() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    _insert_result(regime_analysis_id, "trending")
    streak = compute_longest_regime_duration(regime_analysis_id)
    assert isinstance(streak, RegimeStreak)
    assert streak.regime_classification == "trending"
    assert streak.run_count == 1


def test_compute_longest_regime_duration_finds_longest_streak() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    _insert_result(regime_analysis_id, "trending")
    _insert_result(regime_analysis_id, "trending")
    _insert_result(regime_analysis_id, "trending")
    _insert_result(regime_analysis_id, "range_bound")
    _insert_result(regime_analysis_id, "range_bound")
    streak = compute_longest_regime_duration(regime_analysis_id)
    assert streak is not None
    assert streak.regime_classification == "trending"
    assert streak.run_count == 3


def test_compute_longest_regime_duration_streak_in_the_middle() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    _insert_result(regime_analysis_id, "trending")
    _insert_result(regime_analysis_id, "high_volatility")
    _insert_result(regime_analysis_id, "high_volatility")
    _insert_result(regime_analysis_id, "high_volatility")
    _insert_result(regime_analysis_id, "high_volatility")
    _insert_result(regime_analysis_id, "range_bound")
    streak = compute_longest_regime_duration(regime_analysis_id)
    assert streak is not None
    assert streak.regime_classification == "high_volatility"
    assert streak.run_count == 4


def test_compute_longest_regime_duration_none_for_missing_analysis() -> None:
    assert compute_longest_regime_duration(_id()) is None


# --- compute_most_frequent_regime -------------------------------------------------


def test_compute_most_frequent_regime_none_when_no_results() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    assert compute_most_frequent_regime(regime_analysis_id) is None


def test_compute_most_frequent_regime_returns_mode() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    _insert_result(regime_analysis_id, "trending")
    _insert_result(regime_analysis_id, "range_bound")
    _insert_result(regime_analysis_id, "trending")
    _insert_result(regime_analysis_id, "high_volatility")
    _insert_result(regime_analysis_id, "trending")
    assert compute_most_frequent_regime(regime_analysis_id) == "trending"


def test_compute_most_frequent_regime_ties_broken_alphabetically() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    _insert_result(regime_analysis_id, "trending")
    _insert_result(regime_analysis_id, "low_volatility")
    assert compute_most_frequent_regime(regime_analysis_id) == "low_volatility"


# --- compute_transition_frequency -------------------------------------------------


def test_compute_transition_frequency_none_when_no_history() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    assert compute_transition_frequency(regime_analysis_id) is None


def test_compute_transition_frequency_all_changed() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    _insert_history(
        regime_analysis_id,
        previous_classification="trending",
        new_classification="range_bound",
    )
    _insert_history(
        regime_analysis_id,
        previous_classification="range_bound",
        new_classification="high_volatility",
    )
    assert compute_transition_frequency(regime_analysis_id) == D(1)


def test_compute_transition_frequency_none_changed() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    _insert_history(
        regime_analysis_id,
        previous_classification="trending",
        new_classification="trending",
    )
    assert compute_transition_frequency(regime_analysis_id) == D(0)


def test_compute_transition_frequency_mixed() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    _insert_history(
        regime_analysis_id,
        previous_classification="trending",
        new_classification="trending",
    )
    _insert_history(
        regime_analysis_id,
        previous_classification="trending",
        new_classification="range_bound",
    )
    assert compute_transition_frequency(regime_analysis_id) == D("0.5")


def test_compute_transition_frequency_none_for_missing_analysis() -> None:
    assert compute_transition_frequency(_id()) is None


def test_compute_most_frequent_regime_none_for_missing_analysis() -> None:
    assert compute_most_frequent_regime(_id()) is None


def test_compute_longest_regime_duration_all_same_classification() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    _insert_result(regime_analysis_id, "low_volatility")
    _insert_result(regime_analysis_id, "low_volatility")
    _insert_result(regime_analysis_id, "low_volatility")
    streak = compute_longest_regime_duration(regime_analysis_id)
    assert streak is not None
    assert streak.regime_classification == "low_volatility"
    assert streak.run_count == 3


def test_compute_most_frequent_regime_single_result() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    _insert_result(regime_analysis_id, "momentum_expansion")
    assert compute_most_frequent_regime(regime_analysis_id) == "momentum_expansion"


def test_archive_regime_analysis_records_reason() -> None:
    regime_analysis_id = _id()
    _insert_analysis(regime_analysis_id)
    updated = archive_regime_analysis(
        regime_analysis_id=regime_analysis_id, at=_NOW, reason="no longer needed"
    )
    assert updated.status == "archived"
    assert updated.regime_analysis_id == regime_analysis_id
