"""`alpha_discovery.evidence` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.alpha_discovery.candidates import register_alpha_candidate
from aurum_core.alpha_discovery.evidence import attach_evidence
from aurum_core.alpha_discovery.lifecycle import LifecycleError
from aurum_core.alpha_discovery.monitoring import archive_alpha

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"ad-evi-test-{uuid4().hex[:12]}"


def _candidate_id() -> str:
    return register_alpha_candidate(
        name="test", signal_type="momentum", created_at=_NOW, alpha_candidate_id=_id()
    ).alpha_candidate_id


def test_attach_evidence_creates_real_persisted_row() -> None:
    """`AlphaEvidence` is a genuine, separately-persisted entity, not
    an event payload (ADR-0037 Context)."""
    candidate_id = _candidate_id()
    evidence = attach_evidence(
        alpha_candidate_id=candidate_id,
        evidence_type="market_universe",
        reference="mu-1",
        summary="Correlation confirms co-movement",
        at=_NOW,
    )
    assert evidence.alpha_candidate_id == candidate_id
    assert evidence.evidence_type == "market_universe"
    assert evidence.reference == "mu-1"
    assert evidence.summary == "Correlation confirms co-movement"


def test_attach_evidence_generates_id_when_not_supplied() -> None:
    candidate_id = _candidate_id()
    evidence = attach_evidence(
        alpha_candidate_id=candidate_id,
        evidence_type="hypothesis_engine",
        reference="hyp-1",
        summary="d",
        at=_NOW,
    )
    assert evidence.evidence_id


def test_attach_evidence_accepts_unknown_evidence_type() -> None:
    candidate_id = _candidate_id()
    evidence = attach_evidence(
        alpha_candidate_id=candidate_id,
        evidence_type="a_future_module",
        reference="ref-1",
        summary="d",
        at=_NOW,
    )
    assert evidence.evidence_type == "a_future_module"


def test_attach_evidence_rejects_blank_evidence_type() -> None:
    candidate_id = _candidate_id()
    with pytest.raises(ValueError, match="evidence_type"):
        attach_evidence(
            alpha_candidate_id=candidate_id,
            evidence_type="  ",
            reference="ref-1",
            summary="d",
            at=_NOW,
        )


def test_attach_evidence_rejects_blank_reference() -> None:
    candidate_id = _candidate_id()
    with pytest.raises(ValueError, match="reference"):
        attach_evidence(
            alpha_candidate_id=candidate_id,
            evidence_type="hypothesis_engine",
            reference=" ",
            summary="d",
            at=_NOW,
        )


def test_attach_evidence_rejects_blank_summary() -> None:
    candidate_id = _candidate_id()
    with pytest.raises(ValueError, match="summary"):
        attach_evidence(
            alpha_candidate_id=candidate_id,
            evidence_type="hypothesis_engine",
            reference="ref-1",
            summary=" ",
            at=_NOW,
        )


def test_attach_evidence_rejects_archived_candidate() -> None:
    candidate_id = _candidate_id()
    archive_alpha(alpha_candidate_id=candidate_id, at=_NOW, reason="done")
    with pytest.raises(LifecycleError):
        attach_evidence(
            alpha_candidate_id=candidate_id,
            evidence_type="monte_carlo_scenario_engine",
            reference="mc-1",
            summary="d",
            at=_NOW,
        )


def test_multiple_evidence_rows_per_candidate_are_legal() -> None:
    candidate_id = _candidate_id()
    first = attach_evidence(
        alpha_candidate_id=candidate_id,
        evidence_type="market_universe",
        reference="mu-1",
        summary="a",
        at=_NOW,
    )
    second = attach_evidence(
        alpha_candidate_id=candidate_id,
        evidence_type="research_registry",
        reference="rr-1",
        summary="b",
        at=_NOW,
    )
    assert first.evidence_id != second.evidence_id
