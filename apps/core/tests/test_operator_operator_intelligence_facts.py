"""`operator.operator_intelligence.facts.gather_operator_facts` tests.
Requires a real Postgres with migrations applied.

**`AllocationSet` is a global singleton** (ADR-0050 Context): a later
`build_real_governance_chain` call supersedes whichever allocation set
was current before it, platform-wide -- and since pytest collects every
test file's own module-level code before any test body runs
(`[[aurum-test-isolation-pattern]]` Milestone 50 addendum), a
module-level "current chain" fixture is unsafe once this file needs
*two* genuinely different scenarios. Each scenario that depends on being
the *current* allocation set is therefore built fresh, inline, within
the one test function that checks it immediately afterward -- never a
module-level fixture -- exactly mirroring that established fix.
"""

from datetime import UTC, datetime

import pytest

from aurum_core.operator.operator_intelligence.facts import (
    OperatorEvidenceInput,
    gather_operator_facts,
)
from support.operator_intelligence_fixtures import build_real_governance_chain

_FAR_PAST = datetime(2000, 1, 1, tzinfo=UTC)


def test_gather_operator_facts_raises_for_naive_datetime() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        gather_operator_facts(as_of=datetime(2024, 1, 1))


def test_gather_operator_facts_far_past_returns_empty_state() -> None:
    facts = gather_operator_facts(as_of=_FAR_PAST)
    assert facts.allocation_set is None
    assert facts.risk_review is None
    assert facts.risk_decision is None
    assert facts.decision is None
    assert facts.allocations == ()
    assert facts.opportunities == {}


def test_gather_operator_facts_default_evidence_when_none_supplied() -> None:
    facts = gather_operator_facts(as_of=_FAR_PAST)
    assert facts.evidence == OperatorEvidenceInput()


def test_gather_operator_facts_threads_evidence_through() -> None:
    evidence = OperatorEvidenceInput(market_data_freshness_minutes=42)
    facts = gather_operator_facts(as_of=_FAR_PAST, evidence=evidence)
    assert facts.evidence.market_data_freshness_minutes == 42


def test_gather_operator_facts_as_of_recorded() -> None:
    now = datetime.now(UTC)
    facts = gather_operator_facts(as_of=now)
    assert facts.as_of == now


def test_gather_operator_facts_full_chain_end_to_end() -> None:
    """One comprehensive test, one fresh inline chain, checked
    immediately -- covers the full-chain pickup, allocated-opportunity
    facts, validation-study inclusion, and the two bounded-tuple fields
    in a single pass, so no other test's own later chain build can
    supersede this one out from under it before it is checked."""
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at)
    facts = gather_operator_facts(as_of=at)

    assert facts.allocation_set is not None
    assert facts.allocation_set.allocation_set_id == chain["allocation_set_id"]
    assert facts.risk_review is not None
    assert facts.risk_review.risk_review_id == chain["risk_review_id"]
    assert facts.risk_decision is not None
    assert facts.decision is not None
    assert facts.decision.decision_id == chain["decision_id"]

    assert chain["opportunity_id"] in facts.opportunities
    assert chain["edge_id"] in facts.edges
    assert chain["opportunity_id"] in facts.opportunity_rankings
    assert chain["edge_id"] in facts.edge_health

    validation = facts.opportunity_validations.get(chain["opportunity_id"])
    assert validation is not None
    assert validation.validation_study_id == chain["validation_study_id"]

    assert isinstance(facts.allocation_constraints, tuple)
    assert isinstance(facts.risk_violations, tuple)


def test_gather_operator_facts_minimal_chain_has_no_validation_or_decision() -> None:
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at, validate=False, publish=False)
    facts = gather_operator_facts(as_of=at)

    assert chain["validation_study_id"] == ""
    assert chain["decision_id"] == ""
    assert facts.allocation_set is not None
    assert facts.allocation_set.allocation_set_id == chain["allocation_set_id"]
    assert chain["opportunity_id"] not in facts.opportunity_validations
    assert facts.decision is None
