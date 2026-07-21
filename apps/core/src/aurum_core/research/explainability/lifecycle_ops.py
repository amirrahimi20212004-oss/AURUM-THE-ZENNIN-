"""`publish_explanation`/`archive_explanation` -- the two lifecycle
operations beyond `generate_explanation` itself (`docs/65` §5.4,
ADR-0049). `archive_explanation` is the universal escape hatch, legal
from any non-terminal status, mirroring `retire_edge`/
`archive_opportunity`/`archive_task`'s identical precedent.
"""

from datetime import datetime

from aurum_core.common.time import require_utc
from aurum_core.research.explainability import events, repository
from aurum_core.research.explainability.lifecycle import (
    assert_legal_explanation_transition,
)


def publish_explanation(*, explanation_id: str, at: datetime) -> repository.Explanation:
    """`docs/65` §5.4. Requires the explanation to exist and be in
    status `generated`."""
    require_utc(at, field_name="at")
    explanation = repository.assemble_explanation(explanation_id)
    assert_legal_explanation_transition(explanation.status, "published")
    events.record_event(
        explanation_id=explanation_id,
        kind="ExplanationPublished",
        payload={},
        recorded_at=at,
    )
    return repository.assemble_explanation(explanation_id)


def archive_explanation(
    *, explanation_id: str, at: datetime, reason: str
) -> repository.Explanation:
    """`docs/65` §5.4. Legal from any non-terminal status. Requires a
    non-blank `reason`."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    require_utc(at, field_name="at")
    explanation = repository.assemble_explanation(explanation_id)
    assert_legal_explanation_transition(explanation.status, "archived")
    events.record_event(
        explanation_id=explanation_id,
        kind="ExplanationArchived",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_explanation(explanation_id)
