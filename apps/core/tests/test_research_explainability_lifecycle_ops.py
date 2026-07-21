"""`research.explainability.lifecycle_ops` (`publish_explanation`,
`archive_explanation`) tests. Requires a real Postgres with migrations
applied.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from aurum_core.research.edge_lifecycle import register_edge
from aurum_core.research.explainability.generation import generate_explanation
from aurum_core.research.explainability.lifecycle import ExplanationLifecycleError
from aurum_core.research.explainability.lifecycle_ops import (
    archive_explanation,
    publish_explanation,
)
from aurum_core.research.explainability.repository import (
    assemble_explanation,
    get_current_explanation_for_target,
    get_latest_explanation_for_target,
    list_explanation_history,
)

_NOW = datetime.now(UTC)


def _id(prefix: str = "lifecycle-ops-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_edge_explanation() -> str:
    edge_id = f"edge-{uuid4().hex[:12]}"
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    explanation = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    return explanation.explanation_id


# --- publish_explanation -------------------------------------------------


def test_publish_explanation_from_generated_succeeds() -> None:
    explanation_id = _new_edge_explanation()
    published = publish_explanation(explanation_id=explanation_id, at=_NOW)
    assert published.status == "published"


def test_publish_explanation_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        publish_explanation(explanation_id=_id("unknown"), at=_NOW)


def test_publish_explanation_rejects_already_published() -> None:
    explanation_id = _new_edge_explanation()
    publish_explanation(explanation_id=explanation_id, at=_NOW)
    with pytest.raises(ExplanationLifecycleError):
        publish_explanation(
            explanation_id=explanation_id, at=_NOW + timedelta(seconds=1)
        )


def test_publish_explanation_rejects_archived() -> None:
    explanation_id = _new_edge_explanation()
    archive_explanation(explanation_id=explanation_id, at=_NOW, reason="cleanup")
    with pytest.raises(ExplanationLifecycleError):
        publish_explanation(
            explanation_id=explanation_id, at=_NOW + timedelta(seconds=1)
        )


def test_publish_explanation_fires_explanation_published_event() -> None:
    explanation_id = _new_edge_explanation()
    publish_explanation(explanation_id=explanation_id, at=_NOW)
    history = list_explanation_history(explanation_id)
    assert any(h.kind == "ExplanationPublished" for h in history)


# --- archive_explanation -------------------------------------------------


def test_archive_explanation_from_generated_succeeds() -> None:
    explanation_id = _new_edge_explanation()
    archived = archive_explanation(
        explanation_id=explanation_id, at=_NOW, reason="stale"
    )
    assert archived.status == "archived"


def test_archive_explanation_from_published_succeeds() -> None:
    explanation_id = _new_edge_explanation()
    publish_explanation(explanation_id=explanation_id, at=_NOW)
    archived = archive_explanation(
        explanation_id=explanation_id, at=_NOW + timedelta(seconds=1), reason="stale"
    )
    assert archived.status == "archived"


def test_archive_explanation_from_superseded_succeeds() -> None:
    edge_id = f"edge-{uuid4().hex[:12]}"
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    first = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    generate_explanation(
        target_type="edge", target_id=edge_id, at=_NOW + timedelta(seconds=1)
    )
    assert assemble_explanation(first.explanation_id).status == "superseded"
    archived = archive_explanation(
        explanation_id=first.explanation_id,
        at=_NOW + timedelta(seconds=2),
        reason="cleanup",
    )
    assert archived.status == "archived"


def test_archive_explanation_rejects_already_archived() -> None:
    explanation_id = _new_edge_explanation()
    archive_explanation(explanation_id=explanation_id, at=_NOW, reason="first")
    with pytest.raises(ExplanationLifecycleError):
        archive_explanation(
            explanation_id=explanation_id,
            at=_NOW + timedelta(seconds=1),
            reason="second",
        )


def test_archive_explanation_rejects_blank_reason() -> None:
    explanation_id = _new_edge_explanation()
    with pytest.raises(ValueError, match="reason"):
        archive_explanation(explanation_id=explanation_id, at=_NOW, reason=" ")


def test_archive_explanation_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        archive_explanation(explanation_id=_id("unknown"), at=_NOW, reason="n/a")


def test_archive_explanation_fires_explanation_archived_event_with_reason() -> None:
    explanation_id = _new_edge_explanation()
    archive_explanation(
        explanation_id=explanation_id, at=_NOW, reason="no longer relevant"
    )
    history = list_explanation_history(explanation_id)
    archived_events = [h for h in history if h.kind == "ExplanationArchived"]
    assert len(archived_events) == 1
    assert archived_events[0].payload == {"reason": "no longer relevant"}


# --- version continuation after a direct archive (no supersession) -------------------------------------------------


def test_generation_after_direct_archive_continues_version_without_supersession() -> (
    None
):
    """`docs/65` §5.2/ADR-0049 Context: a manually-archived explanation
    leaves no "current" one -- the next generation for the same target
    still continues from the highest version ever reached, but fires no
    `ExplanationSuperseded` (there is nothing left to supersede)."""
    edge_id = f"edge-{uuid4().hex[:12]}"
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    first = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    archive_explanation(explanation_id=first.explanation_id, at=_NOW, reason="manual")
    assert get_current_explanation_for_target("edge", edge_id) is None

    second = generate_explanation(
        target_type="edge", target_id=edge_id, at=_NOW + timedelta(seconds=1)
    )
    assert second.version == 2
    history = list_explanation_history(first.explanation_id)
    assert not any(h.kind == "ExplanationSuperseded" for h in history)
    latest = get_latest_explanation_for_target("edge", edge_id)
    assert latest is not None
    assert latest.explanation_id == second.explanation_id


# --- additional coverage -------------------------------------------------


def test_publish_then_archive_full_flow() -> None:
    explanation_id = _new_edge_explanation()
    publish_explanation(explanation_id=explanation_id, at=_NOW)
    archived = archive_explanation(
        explanation_id=explanation_id, at=_NOW + timedelta(seconds=1), reason="done"
    )
    assert archived.status == "archived"
    history = list_explanation_history(explanation_id)
    assert [h.kind for h in history] == [
        "ExplanationGenerated",
        "ExplanationPublished",
        "ExplanationArchived",
    ]


def test_archiving_one_target_does_not_affect_a_sibling_targets_explanation() -> None:
    first_id = _new_edge_explanation()
    second_id = _new_edge_explanation()
    archive_explanation(explanation_id=first_id, at=_NOW, reason="isolated")
    assert assemble_explanation(first_id).status == "archived"
    assert assemble_explanation(second_id).status == "generated"


def test_publish_explanation_rejects_superseded() -> None:
    edge_id = f"edge-{uuid4().hex[:12]}"
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    first = generate_explanation(target_type="edge", target_id=edge_id, at=_NOW)
    generate_explanation(
        target_type="edge", target_id=edge_id, at=_NOW + timedelta(seconds=1)
    )
    with pytest.raises(ExplanationLifecycleError):
        publish_explanation(
            explanation_id=first.explanation_id, at=_NOW + timedelta(seconds=2)
        )


def test_archive_explanation_reason_is_recorded_verbatim() -> None:
    explanation_id = _new_edge_explanation()
    reason = "superseded by a corrected upstream analysis"
    archive_explanation(explanation_id=explanation_id, at=_NOW, reason=reason)
    history = list_explanation_history(explanation_id)
    archived = next(h for h in history if h.kind == "ExplanationArchived")
    assert archived.payload["reason"] == reason


def test_publish_explanation_does_not_change_version_or_target() -> None:
    explanation_id = _new_edge_explanation()
    before = assemble_explanation(explanation_id)
    after = publish_explanation(explanation_id=explanation_id, at=_NOW)
    assert after.version == before.version
    assert after.target_id == before.target_id
    assert after.target_type == before.target_type
