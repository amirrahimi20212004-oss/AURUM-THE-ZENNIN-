"""The one-shot creation entry point (`docs/57` §5.2): `create_analysis`
reaches only the first status (`created`) -- every subsequent
transition lives in `monitoring.py`, mirroring every prior module's
identical "create reaches the first status only" split. Always
registers -- there is no gate here.
"""

from datetime import datetime

from aurum_core.analytics import events, repository
from aurum_core.common.identifiers import new_id


def create_analysis(
    *,
    analysis_name: str,
    analysis_type: str,
    version: str,
    created_at: datetime,
    analysis_id: str | None = None,
    notes: str | None = None,
) -> repository.Analysis:
    """`docs/57` §5.2. Always registers -- no significance gate exists
    this milestone, mirroring every prior module's own `create_*` entry
    point. `version` is caller-supplied and immutable -- never
    module-computed or auto-incremented (ADR-0041 Context)."""
    resolved_id = analysis_id or new_id()
    repository.insert_analysis(
        analysis_id=resolved_id,
        analysis_name=analysis_name,
        analysis_type=analysis_type,
        version=version,
        created_at=created_at,
        notes=notes,
    )
    events.record_event(
        analysis_id=resolved_id,
        kind="CREATED",
        payload={"analysis_name": analysis_name, "analysis_type": analysis_type},
        recorded_at=created_at,
    )
    return repository.assemble_analysis(resolved_id)
