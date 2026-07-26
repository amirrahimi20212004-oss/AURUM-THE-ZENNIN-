"""`operator.operator_intelligence.snapshot.build_operator_snapshot`
tests. Requires a real Postgres with migrations applied.

**`AllocationSet` is a global singleton** (ADR-0050 Context) -- every
chain here is built fresh, inline, within the one test function that
checks it immediately afterward, never a module-level fixture (
`[[aurum-test-isolation-pattern]]` Milestone 50 addendum, extended
cross-file).
"""

from datetime import UTC, datetime

from aurum_core.operator.operator_intelligence.facts import OperatorEvidenceInput
from aurum_core.operator.operator_intelligence.snapshot import build_operator_snapshot
from support.operator_intelligence_fixtures import build_real_governance_chain


def test_snapshot_far_past_has_not_ready_readiness() -> None:
    far_past = datetime(2000, 1, 1, tzinfo=UTC)
    snapshot = build_operator_snapshot(as_of=far_past)
    assert snapshot.readiness.level == "not_ready"
    assert snapshot.facts.allocation_set is None


def test_snapshot_full_chain_end_to_end() -> None:
    """One comprehensive test, one fresh inline chain -- as_of, facts,
    readiness/plan/digest/state consistency, and reproducibility, all
    checked in a single pass against the same chain."""
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at)

    snapshot = build_operator_snapshot(as_of=at)
    assert snapshot.as_of == at
    assert snapshot.facts.as_of == at
    assert snapshot.readiness is snapshot.plan.readiness
    assert snapshot.digest.summary.readiness_level == snapshot.plan.readiness.level
    assert snapshot.state.readiness_level == snapshot.readiness.level
    assert snapshot.state.current_allocation_set_id == chain["allocation_set_id"]
    assert snapshot.facts.allocation_set is not None
    assert snapshot.facts.allocation_set.allocation_set_id == chain["allocation_set_id"]

    evidence = OperatorEvidenceInput(market_data_freshness_minutes=200)
    with_evidence = build_operator_snapshot(as_of=at, evidence=evidence)
    assert with_evidence.readiness.market.market_data_freshness_minutes == 200

    reproduced = build_operator_snapshot(as_of=at)
    assert reproduced.readiness.level == snapshot.readiness.level
    assert (
        reproduced.state.current_allocation_set_id
        == snapshot.state.current_allocation_set_id
    )
    assert reproduced.digest.summary.headline == snapshot.digest.summary.headline
