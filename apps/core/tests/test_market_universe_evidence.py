"""`market_universe.evidence` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.market_universe.discovery import discover_relationship
from aurum_core.market_universe.evidence import EvidenceReference, attach_evidence
from aurum_core.market_universe.lifecycle import LifecycleError
from aurum_core.market_universe.markets import register_market
from aurum_core.market_universe.monitoring import (
    activate_relationship,
    retire_relationship,
    validate_relationship,
)

_NOW = datetime.now(UTC)


def _symbol() -> str:
    return f"MU-EVI-{uuid4().hex[:10].upper()}"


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


def _relationship() -> str:
    return discover_relationship(
        market_a_id=_market(),
        market_b_id=_market(),
        relationship_type="correlation",
        discovered_at=_NOW,
    ).relationship_id


def test_attach_evidence_appends_references() -> None:
    relationship_id = _relationship()
    updated = attach_evidence(
        relationship_id=relationship_id,
        references=(
            EvidenceReference(kind="relationship_discovery", reference_id="rd-1"),
            EvidenceReference(
                kind="hypothesis_engine", reference_id="hyp-1", description="seed"
            ),
        ),
        at=_NOW,
    )
    assert len(updated.evidence_references) == 2
    assert updated.evidence_references[0].kind == "relationship_discovery"
    assert updated.evidence_references[1].description == "seed"


def test_attach_evidence_accepts_unknown_kind() -> None:
    """`kind` is a deliberately open string -- unknown modules are
    permitted, mirroring the "Future modules" instruction wording
    (ADR-0034 Context)."""
    relationship_id = _relationship()
    updated = attach_evidence(
        relationship_id=relationship_id,
        references=(EvidenceReference(kind="a_future_module", reference_id="ref-1"),),
        at=_NOW,
    )
    assert updated.evidence_references[0].kind == "a_future_module"


def test_attach_evidence_rejects_empty_references() -> None:
    relationship_id = _relationship()
    with pytest.raises(ValueError, match="non-empty"):
        attach_evidence(relationship_id=relationship_id, references=(), at=_NOW)


def test_attach_evidence_rejects_blank_kind() -> None:
    relationship_id = _relationship()
    with pytest.raises(ValueError, match="kind"):
        attach_evidence(
            relationship_id=relationship_id,
            references=(EvidenceReference(kind="  ", reference_id="ref-1"),),
            at=_NOW,
        )


def test_attach_evidence_rejects_blank_reference_id() -> None:
    relationship_id = _relationship()
    with pytest.raises(ValueError, match="reference_id"):
        attach_evidence(
            relationship_id=relationship_id,
            references=(EvidenceReference(kind="hypothesis_engine", reference_id=" "),),
            at=_NOW,
        )


def test_attach_evidence_legal_before_retired() -> None:
    relationship_id = _relationship()
    validate_relationship(relationship_id=relationship_id, at=_NOW)
    activate_relationship(
        relationship_id=relationship_id, at=_NOW, activated_by="tester"
    )
    updated = attach_evidence(
        relationship_id=relationship_id,
        references=(
            EvidenceReference(kind="behavioural_finance", reference_id="bf-1"),
        ),
        at=_NOW,
    )
    assert updated.status == "active"
    assert len(updated.evidence_references) == 1


def test_attach_evidence_rejects_retired_relationship() -> None:
    relationship_id = _relationship()
    retire_relationship(relationship_id=relationship_id, at=_NOW, reason="stale")
    with pytest.raises(LifecycleError):
        attach_evidence(
            relationship_id=relationship_id,
            references=(
                EvidenceReference(
                    kind="monte_carlo_scenario_engine", reference_id="mc-1"
                ),
            ),
            at=_NOW,
        )
