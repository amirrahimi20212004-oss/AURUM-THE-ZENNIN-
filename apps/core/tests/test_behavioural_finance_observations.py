"""`behavioural_finance.observations` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.behavioural_finance.observations import register_observation

_NOW = datetime.now(UTC)


def _observation_id() -> str:
    return f"bfe-obs-test-{uuid4().hex[:12]}"


def test_register_observation_always_reaches_observed_status() -> None:
    observation = register_observation(
        observation_type="underreaction",
        description="d",
        observed_at=_NOW,
        observation_id=_observation_id(),
    )
    assert observation.status == "observed"


def test_register_observation_generates_id_when_not_supplied() -> None:
    observation = register_observation(
        observation_type="fear",
        description="d",
        observed_at=_NOW,
    )
    assert observation.observation_id


def test_register_observation_stores_optional_fields() -> None:
    observation = register_observation(
        observation_type="panic_buying",
        description="d",
        observed_at=_NOW,
        related_assets=("EURUSD", "GBPUSD"),
        market_regime="risk_on",
        confidence_score=Decimal("0.55"),
        related_relationships=("rel-1", "rel-2"),
        related_hypotheses=("hyp-1",),
        observation_id=_observation_id(),
        notes="registered via smoke path",
    )
    assert observation.related_assets == ("EURUSD", "GBPUSD")
    assert observation.market_regime == "risk_on"
    assert observation.confidence_score == Decimal("0.55")
    assert observation.related_relationships == ("rel-1", "rel-2")
    assert observation.related_hypotheses == ("hyp-1",)
    assert observation.notes == "registered via smoke path"


def test_register_observation_rejects_out_of_range_confidence_score() -> None:
    with pytest.raises(ValueError, match="confidence_score"):
        register_observation(
            observation_type="greed",
            description="d",
            observed_at=_NOW,
            confidence_score=Decimal("1.5"),
            observation_id=_observation_id(),
        )


def test_register_observation_accepts_unknown_category() -> None:
    """`observation_type` is a deliberately open string -- unknown
    categories are permitted, mirroring `research_domain`'s own
    resolution (ADR-0033 Context)."""
    observation = register_observation(
        observation_type="a_brand_new_behavioural_category",
        description="d",
        observed_at=_NOW,
        observation_id=_observation_id(),
    )
    assert observation.observation_type == "a_brand_new_behavioural_category"
