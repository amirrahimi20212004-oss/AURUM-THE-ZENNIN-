"""`market_universe.monitoring` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.market_universe.discovery import discover_relationship
from aurum_core.market_universe.lifecycle import LifecycleError
from aurum_core.market_universe.markets import register_market
from aurum_core.market_universe.monitoring import (
    activate_relationship,
    decay_relationship,
    retire_relationship,
    review_relationship,
    summarize_monitoring,
    validate_relationship,
    weaken_relationship,
)
from aurum_core.market_universe.repository import Relationship

_NOW = datetime.now(UTC)


def _symbol() -> str:
    return f"MU-MON-{uuid4().hex[:10].upper()}"


def _market() -> str:
    return register_market(
        symbol=_symbol(),
        name="Test Market",
        asset_class="fx",
        exchange="FOREX",
        currency="USD",
        country="Global",
        created_at=_NOW,
    ).market_id


def _create() -> Relationship:
    return discover_relationship(
        market_a_id=_market(),
        market_b_id=_market(),
        relationship_type="correlation",
        discovered_at=_NOW,
    )


def _create_validated() -> Relationship:
    relationship = _create()
    return validate_relationship(relationship_id=relationship.relationship_id, at=_NOW)


def _create_active() -> Relationship:
    relationship = _create_validated()
    return activate_relationship(
        relationship_id=relationship.relationship_id, at=_NOW, activated_by="tester"
    )


def _create_weakening() -> Relationship:
    relationship = _create_active()
    return weaken_relationship(relationship_id=relationship.relationship_id, at=_NOW)


def test_validate_requires_discovered_status() -> None:
    relationship = _create_validated()  # already "validated"
    with pytest.raises(LifecycleError):
        validate_relationship(relationship_id=relationship.relationship_id, at=_NOW)


def test_validate_success_may_set_scores() -> None:
    relationship = _create()
    updated = validate_relationship(
        relationship_id=relationship.relationship_id,
        at=_NOW,
        confidence_score=Decimal("0.7"),
        stability_score=Decimal("0.6"),
        half_life=Decimal("5"),
    )
    assert updated.status == "validated"
    assert updated.confidence_score == Decimal("0.7")
    assert updated.stability_score == Decimal("0.6")
    assert updated.half_life == Decimal("5")


def test_validate_rejects_out_of_range_confidence_score() -> None:
    relationship = _create()
    with pytest.raises(ValueError, match="confidence_score"):
        validate_relationship(
            relationship_id=relationship.relationship_id,
            at=_NOW,
            confidence_score=Decimal("-0.1"),
        )


def test_review_requires_non_discovered_non_retired_status() -> None:
    relationship = _create()  # still "discovered"
    with pytest.raises(LifecycleError):
        review_relationship(relationship_id=relationship.relationship_id, at=_NOW)


def test_review_rejects_retired_status() -> None:
    relationship = _create()
    retire_relationship(
        relationship_id=relationship.relationship_id, at=_NOW, reason="x"
    )
    with pytest.raises(LifecycleError):
        review_relationship(relationship_id=relationship.relationship_id, at=_NOW)


def test_review_success_is_status_preserving_and_updates_last_validated_at() -> None:
    relationship = _create_validated()
    before = relationship.last_validated_at
    updated = review_relationship(
        relationship_id=relationship.relationship_id,
        at=_NOW,
        confidence_score=Decimal("0.95"),
    )
    assert updated.status == "validated"  # unchanged
    assert updated.confidence_score == Decimal("0.95")
    assert updated.last_validated_at is not None
    assert before is not None


def test_review_legal_from_active_weakening_and_decayed() -> None:
    active = _create_active()
    updated = review_relationship(relationship_id=active.relationship_id, at=_NOW)
    assert updated.status == "active"

    weakening = _create_weakening()
    updated = review_relationship(relationship_id=weakening.relationship_id, at=_NOW)
    assert updated.status == "weakening"

    decayed = decay_relationship(relationship_id=weakening.relationship_id, at=_NOW)
    updated = review_relationship(relationship_id=decayed.relationship_id, at=_NOW)
    assert updated.status == "decayed"


def test_activate_requires_validated_status() -> None:
    relationship = _create()  # still "discovered"
    with pytest.raises(LifecycleError):
        activate_relationship(
            relationship_id=relationship.relationship_id, at=_NOW, activated_by="tester"
        )


def test_activate_requires_non_empty_activated_by() -> None:
    relationship = _create_validated()
    with pytest.raises(ValueError, match="activated_by"):
        activate_relationship(
            relationship_id=relationship.relationship_id, at=_NOW, activated_by="  "
        )


def test_activate_success() -> None:
    relationship = _create_validated()
    updated = activate_relationship(
        relationship_id=relationship.relationship_id, at=_NOW, activated_by="tester"
    )
    assert updated.status == "active"


def test_weaken_requires_active_status() -> None:
    relationship = _create_validated()  # still "validated"
    with pytest.raises(LifecycleError):
        weaken_relationship(relationship_id=relationship.relationship_id, at=_NOW)


def test_weaken_success_records_caller_supplied_scores() -> None:
    relationship = _create_active()
    updated = weaken_relationship(
        relationship_id=relationship.relationship_id,
        at=_NOW,
        stability_score=Decimal("0.3"),
    )
    assert updated.status == "weakening"
    assert updated.stability_score == Decimal("0.3")


def test_decay_requires_weakening_status() -> None:
    relationship = _create_active()  # still "active"
    with pytest.raises(LifecycleError):
        decay_relationship(relationship_id=relationship.relationship_id, at=_NOW)


def test_decay_success_records_caller_supplied_scores() -> None:
    relationship = _create_weakening()
    updated = decay_relationship(
        relationship_id=relationship.relationship_id,
        at=_NOW,
        stability_score=Decimal("0.05"),
    )
    assert updated.status == "decayed"
    assert updated.stability_score == Decimal("0.05")


def test_retire_legal_from_every_non_terminal_status() -> None:
    discovered = _create()
    updated = retire_relationship(
        relationship_id=discovered.relationship_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "retired"

    validated = _create_validated()
    updated = retire_relationship(
        relationship_id=validated.relationship_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "retired"

    active = _create_active()
    updated = retire_relationship(
        relationship_id=active.relationship_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "retired"

    weakening = _create_weakening()
    updated = retire_relationship(
        relationship_id=weakening.relationship_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "retired"

    decayed = decay_relationship(
        relationship_id=_create_weakening().relationship_id, at=_NOW
    )
    updated = retire_relationship(
        relationship_id=decayed.relationship_id, at=_NOW, reason="done"
    )
    assert updated.status == "retired"


def test_retire_raises_when_already_retired() -> None:
    relationship = _create()
    retire_relationship(
        relationship_id=relationship.relationship_id, at=_NOW, reason="first"
    )
    with pytest.raises(LifecycleError):
        retire_relationship(
            relationship_id=relationship.relationship_id, at=_NOW, reason="second"
        )


def test_summarize_monitoring_reflects_current_state() -> None:
    relationship = _create_active()
    weaken_relationship(
        relationship_id=relationship.relationship_id,
        at=_NOW,
        confidence_score=Decimal("0.4"),
        stability_score=Decimal("0.3"),
        half_life=Decimal("8"),
    )
    snapshot = summarize_monitoring(relationship.relationship_id)
    assert snapshot.status == "weakening"
    assert snapshot.confidence_score == Decimal("0.4")
    assert snapshot.stability_score == Decimal("0.3")
    assert snapshot.half_life == Decimal("8")
    assert snapshot.evidence_count == 0
    assert snapshot.last_validated_at is not None
