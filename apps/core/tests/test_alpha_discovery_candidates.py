"""`alpha_discovery.candidates` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.alpha_discovery.candidates import register_alpha_candidate

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"ad-cand-test-{uuid4().hex[:12]}"


def test_register_alpha_candidate_always_reaches_discovered_status() -> None:
    candidate = register_alpha_candidate(
        name="test", signal_type="momentum", created_at=_NOW, alpha_candidate_id=_id()
    )
    assert candidate.status == "discovered"


def test_register_alpha_candidate_generates_id_when_not_supplied() -> None:
    candidate = register_alpha_candidate(
        name="test", signal_type="momentum", created_at=_NOW
    )
    assert candidate.alpha_candidate_id


def test_register_alpha_candidate_stores_origin_fields() -> None:
    candidate = register_alpha_candidate(
        name="test",
        signal_type="momentum",
        created_at=_NOW,
        source_strategy="strat-1",
        source_hypothesis="hyp-1",
        source_relationship="rel-1",
        experiment_id="exp-1",
        alpha_candidate_id=_id(),
        notes="registered via smoke path",
    )
    assert candidate.source_strategy == "strat-1"
    assert candidate.source_hypothesis == "hyp-1"
    assert candidate.source_relationship == "rel-1"
    assert candidate.experiment_id == "exp-1"
    assert candidate.notes == "registered via smoke path"


def test_register_alpha_candidate_stores_confidence_score() -> None:
    candidate = register_alpha_candidate(
        name="test",
        signal_type="momentum",
        created_at=_NOW,
        confidence_score=Decimal("0.6"),
        alpha_candidate_id=_id(),
    )
    assert candidate.confidence_score == Decimal("0.6")


def test_register_alpha_candidate_starts_with_no_confidence_score_by_default() -> None:
    candidate = register_alpha_candidate(
        name="test", signal_type="momentum", created_at=_NOW, alpha_candidate_id=_id()
    )
    assert candidate.confidence_score is None
    assert candidate.validated_at is None


def test_register_alpha_candidate_rejects_out_of_range_confidence_score() -> None:
    with pytest.raises(ValueError, match="confidence"):
        register_alpha_candidate(
            name="test",
            signal_type="momentum",
            created_at=_NOW,
            confidence_score=Decimal("1.5"),
            alpha_candidate_id=_id(),
        )


def test_register_alpha_candidate_accepts_unknown_signal_type() -> None:
    """`signal_type` is a deliberately open string -- unknown values
    are permitted (ADR-0037 Context)."""
    candidate = register_alpha_candidate(
        name="test",
        signal_type="a_brand_new_signal_type",
        created_at=_NOW,
        alpha_candidate_id=_id(),
    )
    assert candidate.signal_type == "a_brand_new_signal_type"
