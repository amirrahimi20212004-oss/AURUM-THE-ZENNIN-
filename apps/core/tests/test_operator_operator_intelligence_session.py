"""`operator.operator_intelligence.session.open_operator_session` tests.
Requires a real Postgres with migrations applied.

**`AllocationSet` is a global singleton** (ADR-0050 Context) -- every
chain here is built fresh, inline, within the one test function that
checks it immediately afterward, never a module-level fixture (
`[[aurum-test-isolation-pattern]]` Milestone 50 addendum, extended
cross-file).
"""

from datetime import UTC, datetime

import pytest

from aurum_core.operator.operator_intelligence.session import open_operator_session
from support.operator_intelligence_fixtures import build_real_governance_chain


def test_open_operator_session_raises_for_naive_datetime() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        open_operator_session(at=datetime(2024, 1, 1))


def test_open_operator_session_far_past_has_no_opportunity_explanations() -> None:
    far_past = datetime(2000, 1, 1, tzinfo=UTC)
    session = open_operator_session(at=far_past)
    assert session.opportunity_explanations == {}


def test_open_operator_session_full_chain_end_to_end() -> None:
    """One comprehensive test, one fresh inline chain -- session
    identity, operator id threading, snapshot consistency, explanation
    population, and non-determinism of session id (but determinism of
    readiness) across two calls, all in a single pass."""
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at)

    session = open_operator_session(at=at)
    assert session.session_id
    assert session.operator_id is None
    assert session.opened_at == at
    assert session.snapshot.as_of == at
    assert set(session.opportunity_explanations.keys()) == set(
        session.snapshot.facts.opportunities.keys()
    )
    explanation = session.opportunity_explanations[chain["opportunity_id"]]
    assert explanation.target_id == chain["opportunity_id"]
    assert session.decision_explanation.target_id == chain["allocation_set_id"]

    explicit = open_operator_session(at=at, session_id="explicit-session-id")
    assert explicit.session_id == "explicit-session-id"

    identified = open_operator_session(at=at, operator_id="operator-42")
    assert identified.operator_id == "operator-42"

    second = open_operator_session(at=at)
    assert second.session_id != session.session_id
    assert second.snapshot.readiness.level == session.snapshot.readiness.level
