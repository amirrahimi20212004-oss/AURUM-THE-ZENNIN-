"""`operator.operator_intelligence.explanation` tests. Requires a real
Postgres with migrations applied.

**`AllocationSet` is a global singleton** (ADR-0050 Context) -- a
module-level "current chain" fixture is unsafe once *other test files*
in the same session build their own chains too, since pytest collects
every file's own module-level code before any test body runs
(`[[aurum-test-isolation-pattern]]` Milestone 50 addendum, extended
cross-file here exactly as `decision_authorization`'s own generation
tests once required). Every chain here is built fresh, inline, within
the one test function that checks it immediately afterward.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.operator.operator_intelligence.explanation import (
    KNOWN_OPERATOR_EXPLANATION_TARGET_TYPES,
    explain_decision,
    explain_opportunity,
)
from aurum_core.operator.operator_intelligence.facts import (
    OperatorEvidenceInput,
    OperatorFacts,
    gather_operator_facts,
)
from support.operator_intelligence_fixtures import build_real_governance_chain


def test_known_explanation_target_types_registered() -> None:
    assert {
        "opportunity",
        "allocation_set",
        "risk_review",
        "decision",
    } == KNOWN_OPERATOR_EXPLANATION_TARGET_TYPES


def test_explain_opportunity_raises_for_unknown_opportunity() -> None:
    at = datetime.now(UTC)
    facts = gather_operator_facts(as_of=at)
    with pytest.raises(LookupError):
        explain_opportunity(facts, opportunity_id=f"nonexistent-{uuid4().hex[:12]}")


def test_explain_opportunity_full_chain_end_to_end() -> None:
    """One comprehensive test, one fresh inline chain -- why/why-not/
    what-changed/what-would-invalidate/evidence-ids/target fields, all
    checked in a single pass against the same chain."""
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at)
    facts = gather_operator_facts(as_of=at)

    explanation = explain_opportunity(facts, opportunity_id=chain["opportunity_id"])
    assert explanation.target_type == "opportunity"
    assert explanation.target_id == chain["opportunity_id"]
    assert "rank" in explanation.why.lower()
    assert chain["validation_study_id"] in explanation.why
    assert explanation.why_not is None
    assert chain["validation_study_id"] in explanation.evidence_ids
    assert len(explanation.evidence_ids) >= 2
    assert explanation.what_changed
    assert "validation" in explanation.what_would_invalidate.lower()
    assert "risk" in explanation.what_would_invalidate.lower()


def test_explain_opportunity_without_validation_has_why_not() -> None:
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at, validate=False)
    facts = gather_operator_facts(as_of=at)
    explanation = explain_opportunity(facts, opportunity_id=chain["opportunity_id"])
    assert explanation.why_not is not None
    assert "no validation study" in explanation.why_not.lower()


def test_explain_opportunity_not_allocated_returns_insufficient_evidence_template() -> (
    None
):
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at)
    facts = gather_operator_facts(as_of=at)
    synthetic = OperatorFacts(
        as_of=facts.as_of,
        allocation_set=facts.allocation_set,
        allocations=(),
        allocation_constraints=facts.allocation_constraints,
        risk_review=facts.risk_review,
        risk_violations=facts.risk_violations,
        risk_decision=facts.risk_decision,
        decision=facts.decision,
        opportunities={
            chain["opportunity_id"]: facts.opportunities[chain["opportunity_id"]]
        },
        opportunity_rankings={},
        edges={},
        edge_health={},
        opportunity_validations={},
        evidence=facts.evidence,
    )
    explanation = explain_opportunity(synthetic, opportunity_id=chain["opportunity_id"])
    assert explanation.evidence_ids == ()
    assert "not part of the current allocation" in explanation.why


def test_explain_decision_full_chain_end_to_end() -> None:
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at)
    facts = gather_operator_facts(as_of=at)

    explanation = explain_decision(facts)
    assert explanation.target_id == chain["allocation_set_id"]
    assert "approved" in explanation.why or "rejected" in explanation.why
    assert chain["decision_id"] in explanation.evidence_ids
    assert "superseded" in explanation.what_would_invalidate.lower()
    if facts.decision is not None and facts.decision.outcome != "rejected":
        assert explanation.why_not is None


def test_explain_decision_none_when_no_allocation_set() -> None:
    empty = OperatorFacts(
        as_of=datetime.now(UTC),
        allocation_set=None,
        allocations=(),
        allocation_constraints=(),
        risk_review=None,
        risk_violations=(),
        risk_decision=None,
        decision=None,
        opportunities={},
        opportunity_rankings={},
        edges={},
        edge_health={},
        opportunity_validations={},
        evidence=OperatorEvidenceInput(),
    )
    explanation = explain_decision(empty)
    assert explanation.target_id == ""
    assert explanation.evidence_ids == ()


def test_explain_decision_no_decision_yet() -> None:
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at, publish=False)
    facts = gather_operator_facts(as_of=at)
    explanation = explain_decision(facts)
    assert explanation.target_id == chain["allocation_set_id"]
    assert "no decision has been authorized" in explanation.why.lower()
    assert explanation.evidence_ids == ()
