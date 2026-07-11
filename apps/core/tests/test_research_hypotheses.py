"""Hypothesis registration tests (DOC-15 §4.2-§4.3). Requires a real
Postgres with migrations applied.
"""

import pytest

from aurum_core.research.hypotheses import (
    HypothesisError,
    get_hypothesis,
    latest_status,
    record_hypothesis_status,
    register_hypothesis,
)

_BASE_KWARGS = {
    "family_id": "test-family-1",
    "statement": "Test statement.",
    "mechanism_reasoning": "Test causal mechanism.",
    "source": "human",
    "registered_by": "test-suite",
}


def test_register_hypothesis_is_idempotent() -> None:
    first = register_hypothesis(hypothesis_id="H-TEST-0001", **_BASE_KWARGS)
    second = register_hypothesis(hypothesis_id="H-TEST-0001", **_BASE_KWARGS)
    assert first == second == "H-TEST-0001"


def test_register_hypothesis_records_initial_draft_status() -> None:
    register_hypothesis(hypothesis_id="H-TEST-0002", **_BASE_KWARGS)
    assert latest_status("H-TEST-0002") == "draft"


def test_get_hypothesis_round_trips_fields() -> None:
    register_hypothesis(hypothesis_id="H-TEST-0003", **_BASE_KWARGS)
    row = get_hypothesis("H-TEST-0003")
    assert row["family_id"] == "test-family-1"
    assert row["statement"] == "Test statement."


def test_get_hypothesis_raises_for_unknown() -> None:
    with pytest.raises(LookupError):
        get_hypothesis("H-NEVER-REGISTERED")


def test_register_hypothesis_rejects_empty_mechanism_reasoning() -> None:
    kwargs = dict(_BASE_KWARGS)
    kwargs["mechanism_reasoning"] = "   "
    with pytest.raises(HypothesisError, match="mechanism_reasoning"):
        register_hypothesis(hypothesis_id="H-TEST-EMPTY-MECH", **kwargs)


def test_record_hypothesis_status_appends_transition() -> None:
    register_hypothesis(hypothesis_id="H-TEST-0004", **_BASE_KWARGS)
    record_hypothesis_status(
        hypothesis_id="H-TEST-0004", status="registered", note="advanced"
    )
    assert latest_status("H-TEST-0004") == "registered"


def test_record_hypothesis_status_rejects_unknown_hypothesis() -> None:
    with pytest.raises(HypothesisError, match="unregistered"):
        record_hypothesis_status(
            hypothesis_id="H-NEVER-REGISTERED-2", status="registered", note="x"
        )


def test_record_hypothesis_status_rejects_invalid_status() -> None:
    register_hypothesis(hypothesis_id="H-TEST-0005", **_BASE_KWARGS)
    with pytest.raises(HypothesisError, match="status must be one of"):
        record_hypothesis_status(
            hypothesis_id="H-TEST-0005", status="promoted!!", note="x"
        )


def test_latest_status_is_none_for_unregistered() -> None:
    assert latest_status("H-NEVER-REGISTERED-3") is None
