"""The one-shot creation entry point (`docs/53` §5.2): `register_alpha_
candidate` reaches only the first status (`discovered`) -- every
subsequent transition lives in `monitoring.py`, mirroring every prior
module's identical "create reaches the first status only" split.
Always registers -- there is no gate here. `source_strategy`/
`source_hypothesis`/`source_relationship`/`experiment_id` are opaque,
caller-supplied strings, never dereferenced (ADR-0037 Context) -- the
first entity in this sub-arc with zero intra-context reference fields
to validate.
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.alpha_discovery import events, repository
from aurum_core.alpha_discovery.classification import validate_confidence
from aurum_core.common.identifiers import new_id


def register_alpha_candidate(
    *,
    name: str,
    signal_type: str,
    created_at: datetime,
    source_strategy: str | None = None,
    source_hypothesis: str | None = None,
    source_relationship: str | None = None,
    experiment_id: str | None = None,
    confidence_score: Decimal | None = None,
    alpha_candidate_id: str | None = None,
    notes: str | None = None,
) -> repository.AlphaCandidate:
    """`docs/53` §5.2. Always registers -- no significance gate exists
    this milestone, mirroring every prior module's own `create_*`/
    `register_*` entry point."""
    if confidence_score is not None:
        validate_confidence(confidence_score)

    resolved_id = alpha_candidate_id or new_id()
    repository.insert_candidate(
        alpha_candidate_id=resolved_id,
        name=name,
        signal_type=signal_type,
        created_at=created_at,
        source_strategy=source_strategy,
        source_hypothesis=source_hypothesis,
        source_relationship=source_relationship,
        experiment_id=experiment_id,
        notes=notes,
    )
    events.record_event(
        alpha_candidate_id=resolved_id,
        kind="DISCOVERED",
        payload={
            "name": name,
            "signal_type": signal_type,
            "confidence_score": (
                str(confidence_score) if confidence_score is not None else None
            ),
        },
        recorded_at=created_at,
    )
    return repository.assemble_candidate(resolved_id)
