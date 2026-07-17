"""`relationship_discovery.monitoring` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.relationship_discovery.discovery import discover_relationship
from aurum_core.relationship_discovery.lifecycle import LifecycleError
from aurum_core.relationship_discovery.monitoring import (
    StabilityParameters,
    activate_relationship,
    evaluate_stability,
    retire_relationship,
    revalidate_relationship,
    summarize_monitoring,
)
from aurum_core.relationship_discovery.repository import Relationship

_NOW = datetime.now(UTC)


def _relationship_id() -> str:
    return f"rd-mon-test-{uuid4().hex[:12]}"


def _discover(relationship_id: str | None = None) -> Relationship:
    outcome = discover_relationship(
        relationship_id=relationship_id or _relationship_id(),
        asset_a="XAUUSD",
        asset_b="XAGUSD",
        relationship_type="correlation",
        metric_value=Decimal("0.8"),
        sample_size=50,
        discovered_at=_NOW,
    )
    assert outcome.relationship is not None
    return outcome.relationship


def _discover_and_activate() -> Relationship:
    relationship = _discover()
    revalidate_relationship(
        relationship_id=relationship.relationship_id,
        metric_value=Decimal("0.85"),
        sample_size=60,
        at=_NOW,
    )
    return activate_relationship(
        relationship_id=relationship.relationship_id, at=_NOW, activated_by="tester"
    )


def test_revalidate_transitions_candidate_to_validated_on_first_success() -> None:
    relationship = _discover()
    updated = revalidate_relationship(
        relationship_id=relationship.relationship_id,
        metric_value=Decimal("0.85"),
        sample_size=60,
        at=_NOW,
    )
    assert updated.status == "validated"
    assert updated.validation_count == 2


def test_revalidate_stays_validated_on_subsequent_success() -> None:
    relationship = _discover()
    revalidate_relationship(
        relationship_id=relationship.relationship_id,
        metric_value=Decimal("0.85"),
        sample_size=60,
        at=_NOW,
    )
    updated = revalidate_relationship(
        relationship_id=relationship.relationship_id,
        metric_value=Decimal("0.9"),
        sample_size=70,
        at=_NOW,
    )
    assert updated.status == "validated"
    assert updated.validation_count == 3


def test_revalidate_records_failure_without_status_change() -> None:
    relationship = _discover()
    updated = revalidate_relationship(
        relationship_id=relationship.relationship_id,
        metric_value=Decimal("0.1"),
        sample_size=60,
        at=_NOW,
    )
    assert updated.status == "candidate"
    assert updated.failure_count == 1
    assert updated.validation_count == 1


def test_revalidate_raises_when_decayed() -> None:
    relationship = _discover_and_activate()
    evaluate_stability(
        relationship_id=relationship.relationship_id,
        latest_stability_score=Decimal("0.4"),
        latest_strength_score=Decimal("0.7"),
        at=_NOW,
    )
    evaluate_stability(
        relationship_id=relationship.relationship_id,
        latest_stability_score=Decimal("0.1"),
        latest_strength_score=Decimal("0.5"),
        at=_NOW,
    )
    with pytest.raises(LifecycleError):
        revalidate_relationship(
            relationship_id=relationship.relationship_id,
            metric_value=Decimal("0.9"),
            sample_size=60,
            at=_NOW,
        )


def test_revalidate_raises_when_retired() -> None:
    relationship = _discover()
    retire_relationship(
        relationship_id=relationship.relationship_id, reason="done", at=_NOW
    )
    with pytest.raises(LifecycleError):
        revalidate_relationship(
            relationship_id=relationship.relationship_id,
            metric_value=Decimal("0.9"),
            sample_size=60,
            at=_NOW,
        )


def test_activate_requires_validated_status() -> None:
    relationship = _discover()  # still "candidate"
    with pytest.raises(LifecycleError):
        activate_relationship(
            relationship_id=relationship.relationship_id,
            at=_NOW,
            activated_by="tester",
        )


def test_activate_requires_non_empty_activated_by() -> None:
    relationship = _discover()
    revalidate_relationship(
        relationship_id=relationship.relationship_id,
        metric_value=Decimal("0.85"),
        sample_size=60,
        at=_NOW,
    )
    with pytest.raises(ValueError, match="activated_by"):
        activate_relationship(
            relationship_id=relationship.relationship_id, at=_NOW, activated_by="   "
        )


def test_activate_success() -> None:
    relationship = _discover()
    revalidate_relationship(
        relationship_id=relationship.relationship_id,
        metric_value=Decimal("0.85"),
        sample_size=60,
        at=_NOW,
    )
    updated = activate_relationship(
        relationship_id=relationship.relationship_id, at=_NOW, activated_by="tester"
    )
    assert updated.status == "active"


def test_evaluate_stability_weakens_active_below_threshold() -> None:
    relationship = _discover_and_activate()
    updated = evaluate_stability(
        relationship_id=relationship.relationship_id,
        latest_stability_score=Decimal("0.3"),
        latest_strength_score=Decimal("0.7"),
        at=_NOW,
    )
    assert updated.status == "weakening"
    assert updated.stability_score == Decimal("0.3")


def test_evaluate_stability_noop_when_active_above_threshold() -> None:
    relationship = _discover_and_activate()
    updated = evaluate_stability(
        relationship_id=relationship.relationship_id,
        latest_stability_score=Decimal("0.9"),
        latest_strength_score=Decimal("0.8"),
        at=_NOW,
    )
    assert updated.status == "active"


def test_evaluate_stability_decays_weakening_below_threshold() -> None:
    relationship = _discover_and_activate()
    evaluate_stability(
        relationship_id=relationship.relationship_id,
        latest_stability_score=Decimal("0.3"),
        latest_strength_score=Decimal("0.7"),
        at=_NOW,
    )
    updated = evaluate_stability(
        relationship_id=relationship.relationship_id,
        latest_stability_score=Decimal("0.1"),
        latest_strength_score=Decimal("0.5"),
        at=_NOW,
    )
    assert updated.status == "decayed"


def test_evaluate_stability_noop_when_weakening_above_decay_threshold() -> None:
    """No automatic recovery: a score back above the decay threshold
    while already `weakening` is a no-op, not a demotion back to
    `active` (ADR-0029 Decision)."""
    relationship = _discover_and_activate()
    evaluate_stability(
        relationship_id=relationship.relationship_id,
        latest_stability_score=Decimal("0.3"),
        latest_strength_score=Decimal("0.7"),
        at=_NOW,
    )
    updated = evaluate_stability(
        relationship_id=relationship.relationship_id,
        latest_stability_score=Decimal("0.9"),
        latest_strength_score=Decimal("0.8"),
        at=_NOW,
    )
    assert updated.status == "weakening"


def test_evaluate_stability_requires_active_or_weakening() -> None:
    relationship = _discover()  # still "candidate"
    with pytest.raises(LifecycleError):
        evaluate_stability(
            relationship_id=relationship.relationship_id,
            latest_stability_score=Decimal("0.1"),
            latest_strength_score=Decimal("0.5"),
            at=_NOW,
        )


def test_evaluate_stability_custom_parameters_are_respected() -> None:
    relationship = _discover_and_activate()
    strict_params = StabilityParameters(
        weakening_stability_threshold=Decimal("0.95"),
        decay_stability_threshold=Decimal("0.05"),
    )
    updated = evaluate_stability(
        relationship_id=relationship.relationship_id,
        latest_stability_score=Decimal("0.9"),
        latest_strength_score=Decimal("0.8"),
        at=_NOW,
        params=strict_params,
    )
    assert updated.status == "weakening"


def test_stability_parameters_rejects_decay_above_weakening() -> None:
    with pytest.raises(ValueError, match="strictly below"):
        StabilityParameters(
            weakening_stability_threshold=Decimal("0.3"),
            decay_stability_threshold=Decimal("0.5"),
        )


def test_retire_relationship_legal_from_candidate() -> None:
    relationship = _discover()
    updated = retire_relationship(
        relationship_id=relationship.relationship_id, reason="no longer needed", at=_NOW
    )
    assert updated.status == "retired"


def test_retire_relationship_legal_from_active() -> None:
    relationship = _discover_and_activate()
    updated = retire_relationship(
        relationship_id=relationship.relationship_id, reason="no longer needed", at=_NOW
    )
    assert updated.status == "retired"


def test_retire_relationship_raises_when_already_retired() -> None:
    relationship = _discover()
    retire_relationship(
        relationship_id=relationship.relationship_id, reason="first", at=_NOW
    )
    with pytest.raises(LifecycleError):
        retire_relationship(
            relationship_id=relationship.relationship_id, reason="second", at=_NOW
        )


def test_summarize_monitoring_computes_drift() -> None:
    relationship = _discover()
    revalidate_relationship(
        relationship_id=relationship.relationship_id,
        metric_value=Decimal("0.9"),
        sample_size=60,
        at=_NOW,
    )
    snapshot = summarize_monitoring(relationship.relationship_id)
    assert snapshot.status == "validated"
    assert snapshot.validation_count == 2
    assert snapshot.drift == Decimal("0.1")  # 0.9 - 0.8
    assert snapshot.last_validation_at is not None


def test_summarize_monitoring_drift_zero_with_single_observation() -> None:
    """With only the discovery-time metric recorded, `first` and
    `latest` are the same single value -- drift is zero, not `None`
    (`None` is reserved for "no metric_value has ever been recorded
    yet," which cannot happen after `discover_relationship` succeeds)."""
    relationship = _discover()
    snapshot = summarize_monitoring(relationship.relationship_id)
    assert snapshot.drift == Decimal("0")
