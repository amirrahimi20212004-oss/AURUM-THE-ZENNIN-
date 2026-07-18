"""`behavioural_finance.repository` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.behavioural_finance.events import record_event
from aurum_core.behavioural_finance.repository import (
    DuplicateObservationError,
    assemble_observation,
    insert_observation,
    list_by_asset,
    list_by_category,
    list_by_hypothesis,
    list_by_market_regime,
    list_by_status,
    list_observations,
)

_NOW = datetime.now(UTC)


def _observation_id() -> str:
    return f"bfe-repo-test-{uuid4().hex[:12]}"


def test_insert_observation_creates_row_with_no_events_yet() -> None:
    observation_id = _observation_id()
    insert_observation(
        observation_id=observation_id,
        observation_type="panic_selling",
        description="test description",
        related_assets=("XAUUSD",),
        related_relationships=("rel-1",),
        related_hypotheses=("hyp-1",),
        observed_at=_NOW,
        market_regime="risk_off",
        notes="test note",
    )
    observation = assemble_observation(observation_id)
    assert observation.status == "observed"
    assert observation.observation_type == "panic_selling"
    assert observation.related_assets == ("XAUUSD",)
    assert observation.market_regime == "risk_off"
    assert observation.confidence_score is None
    assert observation.evidence_references == ()
    assert observation.related_relationships == ("rel-1",)
    assert observation.related_hypotheses == ("hyp-1",)
    assert observation.notes == "test note"
    assert observation.last_review_at == observation.observed_at


def test_insert_observation_rejects_duplicate_id() -> None:
    observation_id = _observation_id()
    insert_observation(
        observation_id=observation_id,
        observation_type="panic_selling",
        description="d",
        related_assets=(),
        related_relationships=(),
        related_hypotheses=(),
        observed_at=_NOW,
    )
    with pytest.raises(DuplicateObservationError):
        insert_observation(
            observation_id=observation_id,
            observation_type="herd_behaviour",
            description="d2",
            related_assets=(),
            related_relationships=(),
            related_hypotheses=(),
            observed_at=_NOW,
        )


def test_insert_observation_rejects_blank_observation_type() -> None:
    with pytest.raises(ValueError, match="observation_type"):
        insert_observation(
            observation_id=_observation_id(),
            observation_type="  ",
            description="d",
            related_assets=(),
            related_relationships=(),
            related_hypotheses=(),
            observed_at=_NOW,
        )


def test_insert_observation_rejects_blank_description() -> None:
    with pytest.raises(ValueError, match="description"):
        insert_observation(
            observation_id=_observation_id(),
            observation_type="fear",
            description=" ",
            related_assets=(),
            related_relationships=(),
            related_hypotheses=(),
            observed_at=_NOW,
        )


def test_insert_observation_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="observed_at"):
        insert_observation(
            observation_id=_observation_id(),
            observation_type="fear",
            description="d",
            related_assets=(),
            related_relationships=(),
            related_hypotheses=(),
            observed_at=datetime(2024, 1, 1),
        )


def test_assemble_observation_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_observation(_observation_id())


def test_status_and_confidence_resolve_from_latest_event() -> None:
    observation_id = _observation_id()
    insert_observation(
        observation_id=observation_id,
        observation_type="anchoring",
        description="d",
        related_assets=(),
        related_relationships=(),
        related_hypotheses=(),
        observed_at=_NOW,
    )
    record_event(
        observation_id=observation_id,
        kind="OBSERVED",
        payload={"confidence_score": "0.4"},
        recorded_at=_NOW,
    )
    observation = assemble_observation(observation_id)
    assert observation.status == "observed"
    assert observation.confidence_score == Decimal("0.4")

    record_event(
        observation_id=observation_id,
        kind="REVIEWED",
        payload={"confidence_score": "0.6"},
        recorded_at=_NOW,
    )
    observation = assemble_observation(observation_id)
    assert observation.status == "reviewed"
    assert observation.confidence_score == Decimal("0.6")

    record_event(
        observation_id=observation_id,
        kind="ACCEPTED",
        payload={"accepted_by": "tester", "confidence_score": "0.8"},
        recorded_at=_NOW,
    )
    observation = assemble_observation(observation_id)
    assert observation.status == "accepted"
    assert observation.confidence_score == Decimal("0.8")

    record_event(
        observation_id=observation_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    observation = assemble_observation(observation_id)
    assert observation.status == "archived"
    assert observation.confidence_score == Decimal("0.8")  # unchanged by ARCHIVED


def test_evidence_associated_event_accumulates_references() -> None:
    observation_id = _observation_id()
    insert_observation(
        observation_id=observation_id,
        observation_type="overreaction",
        description="d",
        related_assets=(),
        related_relationships=(),
        related_hypotheses=(),
        observed_at=_NOW,
    )
    record_event(
        observation_id=observation_id,
        kind="EVIDENCE_ASSOCIATED",
        payload={
            "references": [
                {
                    "kind": "market_observation",
                    "reference_id": "mkt-1",
                    "description": None,
                }
            ]
        },
        recorded_at=_NOW,
    )
    record_event(
        observation_id=observation_id,
        kind="EVIDENCE_ASSOCIATED",
        payload={
            "references": [
                {
                    "kind": "statistical_observation",
                    "reference_id": "stat-1",
                    "description": "volume spike",
                }
            ]
        },
        recorded_at=_NOW,
    )
    observation = assemble_observation(observation_id)
    assert len(observation.evidence_references) == 2
    assert observation.evidence_references[0].reference_id == "mkt-1"
    assert observation.evidence_references[1].reference_id == "stat-1"
    assert observation.evidence_references[1].description == "volume spike"
    # EVIDENCE_ASSOCIATED never changes status
    assert observation.status == "observed"


def test_list_by_category_filters() -> None:
    marker: str = f"category-marker-{uuid4().hex[:8]}"
    observation_id = _observation_id()
    insert_observation(
        observation_id=observation_id,
        observation_type=marker,
        description="d",
        related_assets=(),
        related_relationships=(),
        related_hypotheses=(),
        observed_at=_NOW,
    )
    found = list_by_category(marker)
    assert [o.observation_id for o in found] == [observation_id]


def test_list_by_asset_filters() -> None:
    marker: str = f"asset-marker-{uuid4().hex[:8]}"
    observation_id = _observation_id()
    insert_observation(
        observation_id=observation_id,
        observation_type="fear",
        description="d",
        related_assets=(marker,),
        related_relationships=(),
        related_hypotheses=(),
        observed_at=_NOW,
    )
    found = list_by_asset(marker)
    assert [o.observation_id for o in found] == [observation_id]


def test_list_by_status_filters() -> None:
    marker: str = f"status-marker-{uuid4().hex[:8]}"
    observed_id = _observation_id()
    insert_observation(
        observation_id=observed_id,
        observation_type=marker,
        description="d",
        related_assets=(),
        related_relationships=(),
        related_hypotheses=(),
        observed_at=_NOW,
    )
    reviewed_id = _observation_id()
    insert_observation(
        observation_id=reviewed_id,
        observation_type=marker,
        description="d",
        related_assets=(),
        related_relationships=(),
        related_hypotheses=(),
        observed_at=_NOW,
    )
    record_event(
        observation_id=reviewed_id, kind="REVIEWED", payload={}, recorded_at=_NOW
    )

    observed_only = [
        o for o in list_by_status("observed") if o.observation_type == marker
    ]
    assert [o.observation_id for o in observed_only] == [observed_id]

    reviewed_only = [
        o for o in list_by_status("reviewed") if o.observation_type == marker
    ]
    assert [o.observation_id for o in reviewed_only] == [reviewed_id]


def test_list_by_market_regime_filters() -> None:
    marker: str = f"regime-marker-{uuid4().hex[:8]}"
    observation_id = _observation_id()
    insert_observation(
        observation_id=observation_id,
        observation_type="greed",
        description="d",
        related_assets=(),
        related_relationships=(),
        related_hypotheses=(),
        observed_at=_NOW,
        market_regime=marker,
    )
    found = list_by_market_regime(marker)
    assert [o.observation_id for o in found] == [observation_id]


def test_list_by_hypothesis_filters() -> None:
    marker: str = f"hyp-marker-{uuid4().hex[:8]}"
    observation_id = _observation_id()
    insert_observation(
        observation_id=observation_id,
        observation_type="loss_aversion",
        description="d",
        related_assets=(),
        related_relationships=(),
        related_hypotheses=(marker,),
        observed_at=_NOW,
    )
    found = list_by_hypothesis(marker)
    assert [o.observation_id for o in found] == [observation_id]


def test_list_observations_with_no_filters_includes_created_observation() -> None:
    observation_id = _observation_id()
    insert_observation(
        observation_id=observation_id,
        observation_type="momentum_chasing",
        description="d",
        related_assets=(),
        related_relationships=(),
        related_hypotheses=(),
        observed_at=_NOW,
    )
    all_ids = {o.observation_id for o in list_observations()}
    assert observation_id in all_ids
