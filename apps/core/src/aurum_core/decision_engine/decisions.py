"""The one-shot creation entry point (`docs/56` §5.2): `create_decision`
reaches only the first status (`created`) -- every subsequent
transition lives in `monitoring.py`/`recommendations.py`, mirroring
every prior module's identical "create reaches the first status only"
split. Always registers -- there is no gate here.
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.decision_engine import events, repository


def create_decision(
    *,
    decision_name: str,
    decision_type: str,
    priority: int,
    overall_confidence: Decimal,
    evidence_grade: str,
    created_at: datetime,
    decision_id: str | None = None,
    notes: str | None = None,
) -> repository.Decision:
    """`docs/56` §5.2. Always registers -- no significance gate exists
    this milestone, mirroring every prior module's own `create_*` entry
    point. `overall_confidence`/`evidence_grade` are caller-supplied,
    never computed from attached evidence (ADR-0040 Context)."""
    resolved_id = decision_id or new_id()
    repository.insert_decision(
        decision_id=resolved_id,
        decision_name=decision_name,
        decision_type=decision_type,
        priority=priority,
        overall_confidence=overall_confidence,
        evidence_grade=evidence_grade,
        created_at=created_at,
        notes=notes,
    )
    events.record_event(
        decision_id=resolved_id,
        kind="CREATED",
        payload={"decision_name": decision_name, "decision_type": decision_type},
        recorded_at=created_at,
    )
    return repository.assemble_decision(resolved_id)
