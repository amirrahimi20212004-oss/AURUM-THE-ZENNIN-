"""`research.explainability.repository` tests. Requires a real Postgres
with migrations applied. Uses `insert_explanation`/`events.record_event`
directly (a legitimate repository-testing pattern, mirrors
`test_research_opportunity_ranking_repository.py`'s own precedent) --
bypassing `generation.py` to test the repository's own query logic in
isolation.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research.explainability import events, repository

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "repo-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _insert_explanation(
    *,
    explanation_id: str | None = None,
    target_type: str = "edge",
    target_id: str | None = None,
    version: int = 1,
    target_status_at_generation: str = "active",
    at: datetime = _NOW,
) -> str:
    resolved_id = explanation_id or _id()
    resolved_target_id = target_id or _id("target")
    repository.insert_explanation(
        explanation_id=resolved_id,
        target_type=target_type,
        target_id=resolved_target_id,
        version=version,
        target_status_at_generation=target_status_at_generation,
        created_at=at,
    )
    return resolved_id


# --- insert_explanation / get_explanation_row / assemble_explanation -------------------------------------------------


def test_insert_explanation_creates_row_with_generated_status_by_default() -> None:
    explanation_id = _insert_explanation()
    explanation = repository.assemble_explanation(explanation_id)
    assert explanation.status == "generated"
    assert explanation.version == 1


def test_insert_explanation_rejects_duplicate_explanation_id() -> None:
    explanation_id = _insert_explanation()
    with pytest.raises(repository.DuplicateExplanationError):
        repository.insert_explanation(
            explanation_id=explanation_id,
            target_type="edge",
            target_id="another-target",
            version=1,
            target_status_at_generation="active",
            created_at=_NOW,
        )


def test_insert_explanation_rejects_invalid_target_type() -> None:
    with pytest.raises(ValueError, match="target_type"):
        repository.insert_explanation(
            explanation_id=_id(),
            target_type="not_a_target",
            target_id="t-1",
            version=1,
            target_status_at_generation="active",
            created_at=_NOW,
        )


def test_insert_explanation_rejects_blank_target_id() -> None:
    with pytest.raises(ValueError, match="target_id"):
        repository.insert_explanation(
            explanation_id=_id(),
            target_type="edge",
            target_id=" ",
            version=1,
            target_status_at_generation="active",
            created_at=_NOW,
        )


def test_insert_explanation_rejects_version_below_one() -> None:
    with pytest.raises(ValueError, match="version"):
        repository.insert_explanation(
            explanation_id=_id(),
            target_type="edge",
            target_id="t-1",
            version=0,
            target_status_at_generation="active",
            created_at=_NOW,
        )


def test_insert_explanation_rejects_blank_target_status() -> None:
    with pytest.raises(ValueError, match="target_status_at_generation"):
        repository.insert_explanation(
            explanation_id=_id(),
            target_type="edge",
            target_id="t-1",
            version=1,
            target_status_at_generation=" ",
            created_at=_NOW,
        )


def test_insert_explanation_rejects_naive_created_at() -> None:
    with pytest.raises(ValueError):
        repository.insert_explanation(
            explanation_id=_id(),
            target_type="edge",
            target_id="t-1",
            version=1,
            target_status_at_generation="active",
            created_at=datetime(2026, 1, 1),
        )


def test_get_explanation_row_returns_none_for_unknown_id() -> None:
    assert repository.get_explanation_row(_id("unknown")) is None


def test_assemble_explanation_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        repository.assemble_explanation(_id("unknown"))


def test_assemble_explanation_status_derived_from_events() -> None:
    explanation_id = _insert_explanation()
    events.record_event(
        explanation_id=explanation_id,
        kind="ExplanationPublished",
        payload={},
        recorded_at=_NOW,
    )
    assert repository.assemble_explanation(explanation_id).status == "published"


def test_assemble_explanation_status_is_monotonic_highest_index() -> None:
    explanation_id = _insert_explanation()
    events.record_event(
        explanation_id=explanation_id,
        kind="ExplanationPublished",
        payload={},
        recorded_at=_NOW,
    )
    events.record_event(
        explanation_id=explanation_id,
        kind="ExplanationSuperseded",
        payload={"superseded_by_explanation_id": "x"},
        recorded_at=_NOW + timedelta(seconds=1),
    )
    assert repository.assemble_explanation(explanation_id).status == "superseded"


# --- list_all_explanations / list_explanations_by_status / list_archived_explanations -------------------------------------------------


def test_list_all_explanations_includes_freshly_inserted() -> None:
    before = len(repository.list_all_explanations())
    _insert_explanation()
    after = len(repository.list_all_explanations())
    assert after == before + 1


def test_list_explanations_by_status_filters_correctly() -> None:
    before = len(repository.list_explanations_by_status("archived"))
    explanation_id = _insert_explanation()
    events.record_event(
        explanation_id=explanation_id,
        kind="ExplanationArchived",
        payload={"reason": "test"},
        recorded_at=_NOW,
    )
    after = len(repository.list_explanations_by_status("archived"))
    assert after == before + 1


def test_list_archived_explanations_matches_status_filter() -> None:
    explanation_id = _insert_explanation()
    events.record_event(
        explanation_id=explanation_id,
        kind="ExplanationArchived",
        payload={"reason": "test"},
        recorded_at=_NOW,
    )
    archived_ids = {e.explanation_id for e in repository.list_archived_explanations()}
    assert explanation_id in archived_ids


# --- list_explanations_by_target and wrappers -------------------------------------------------


def test_list_explanations_by_target_orders_by_version() -> None:
    target_id = _id("edge")
    first_id = _insert_explanation(target_id=target_id, version=1, at=_NOW)
    second_id = _insert_explanation(
        target_id=target_id, version=2, at=_NOW + timedelta(seconds=1)
    )
    versions = repository.list_explanations_by_target("edge", target_id)
    assert [v.explanation_id for v in versions] == [first_id, second_id]


def test_list_explanations_by_target_scoped_to_target_type() -> None:
    """The same raw `target_id` string used for two different
    `target_type`s must not be conflated."""
    shared_id = _id("shared")
    _insert_explanation(target_type="edge", target_id=shared_id, version=1)
    _insert_explanation(target_type="opportunity", target_id=shared_id, version=1)
    edge_versions = repository.list_explanations_by_target("edge", shared_id)
    opportunity_versions = repository.list_explanations_by_target(
        "opportunity", shared_id
    )
    assert len(edge_versions) == 1
    assert len(opportunity_versions) == 1
    assert edge_versions[0].explanation_id != opportunity_versions[0].explanation_id


def test_list_explanations_by_edge_wrapper() -> None:
    edge_id = _id("edge")
    explanation_id = _insert_explanation(target_type="edge", target_id=edge_id)
    result = repository.list_explanations_by_edge(edge_id)
    assert [r.explanation_id for r in result] == [explanation_id]


def test_list_explanations_by_opportunity_wrapper() -> None:
    opportunity_id = _id("opp")
    explanation_id = _insert_explanation(
        target_type="opportunity", target_id=opportunity_id
    )
    result = repository.list_explanations_by_opportunity(opportunity_id)
    assert [r.explanation_id for r in result] == [explanation_id]


def test_list_explanations_by_task_wrapper() -> None:
    task_id = _id("task")
    explanation_id = _insert_explanation(target_type="research_task", target_id=task_id)
    result = repository.list_explanations_by_task(task_id)
    assert [r.explanation_id for r in result] == [explanation_id]


# --- get_latest_explanation_for_target / get_explanation_by_version -------------------------------------------------


def test_get_latest_explanation_for_target_returns_none_for_unknown_target() -> None:
    assert repository.get_latest_explanation_for_target("edge", _id("unknown")) is None


def test_get_latest_explanation_for_target_returns_highest_version() -> None:
    target_id = _id("edge")
    _insert_explanation(target_id=target_id, version=1, at=_NOW)
    second_id = _insert_explanation(
        target_id=target_id, version=2, at=_NOW + timedelta(seconds=1)
    )
    latest = repository.get_latest_explanation_for_target("edge", target_id)
    assert latest is not None
    assert latest.explanation_id == second_id


def test_get_latest_explanation_for_target_ignores_status() -> None:
    """The highest version wins regardless of whether it is archived --
    `get_latest_explanation_for_target` never filters by status
    (ADR-0049 Context)."""
    target_id = _id("edge")
    _insert_explanation(target_id=target_id, version=1, at=_NOW)
    second_id = _insert_explanation(
        target_id=target_id, version=2, at=_NOW + timedelta(seconds=1)
    )
    events.record_event(
        explanation_id=second_id,
        kind="ExplanationArchived",
        payload={"reason": "test"},
        recorded_at=_NOW + timedelta(seconds=2),
    )
    latest = repository.get_latest_explanation_for_target("edge", target_id)
    assert latest is not None
    assert latest.explanation_id == second_id
    assert latest.status == "archived"


def test_get_explanation_by_version_returns_matching_version() -> None:
    target_id = _id("edge")
    first_id = _insert_explanation(target_id=target_id, version=1, at=_NOW)
    _insert_explanation(target_id=target_id, version=2, at=_NOW + timedelta(seconds=1))
    result = repository.get_explanation_by_version("edge", target_id, 1)
    assert result is not None
    assert result.explanation_id == first_id


def test_get_explanation_by_version_returns_none_for_missing_version() -> None:
    target_id = _id("edge")
    _insert_explanation(target_id=target_id, version=1)
    assert repository.get_explanation_by_version("edge", target_id, 99) is None


# --- get_current_explanation_for_target -------------------------------------------------


def test_get_current_explanation_for_target_none_when_no_explanation_exists() -> None:
    assert repository.get_current_explanation_for_target("edge", _id("unknown")) is None


def test_get_current_explanation_for_target_returns_generated() -> None:
    target_id = _id("edge")
    explanation_id = _insert_explanation(target_id=target_id, version=1)
    current = repository.get_current_explanation_for_target("edge", target_id)
    assert current is not None
    assert current.explanation_id == explanation_id


def test_get_current_explanation_for_target_returns_published() -> None:
    target_id = _id("edge")
    explanation_id = _insert_explanation(target_id=target_id, version=1)
    events.record_event(
        explanation_id=explanation_id,
        kind="ExplanationPublished",
        payload={},
        recorded_at=_NOW,
    )
    current = repository.get_current_explanation_for_target("edge", target_id)
    assert current is not None
    assert current.explanation_id == explanation_id


def test_get_current_explanation_for_target_excludes_superseded_and_archived() -> None:
    target_id = _id("edge")
    superseded_id = _insert_explanation(target_id=target_id, version=1)
    events.record_event(
        explanation_id=superseded_id,
        kind="ExplanationSuperseded",
        payload={"superseded_by_explanation_id": "x"},
        recorded_at=_NOW,
    )
    archived_id = _insert_explanation(
        target_id=target_id, version=2, at=_NOW + timedelta(seconds=1)
    )
    events.record_event(
        explanation_id=archived_id,
        kind="ExplanationArchived",
        payload={"reason": "test"},
        recorded_at=_NOW + timedelta(seconds=1),
    )
    assert repository.get_current_explanation_for_target("edge", target_id) is None


def test_get_current_explanation_for_target_picks_highest_version_among_current() -> (
    None
):
    target_id = _id("edge")
    _insert_explanation(target_id=target_id, version=1, at=_NOW)
    second_id = _insert_explanation(
        target_id=target_id, version=2, at=_NOW + timedelta(seconds=1)
    )
    current = repository.get_current_explanation_for_target("edge", target_id)
    assert current is not None
    assert current.explanation_id == second_id


def test_get_current_explanation_for_target_respects_exclude_parameter() -> None:
    target_id = _id("edge")
    explanation_id = _insert_explanation(target_id=target_id, version=1)
    current = repository.get_current_explanation_for_target(
        "edge", target_id, exclude_explanation_id=explanation_id
    )
    assert current is None


# --- list_explanation_history -------------------------------------------------


def test_list_explanation_history_returns_recorded_events_in_order() -> None:
    explanation_id = _insert_explanation()
    events.record_event(
        explanation_id=explanation_id,
        kind="ExplanationPublished",
        payload={},
        recorded_at=_NOW,
    )
    events.record_event(
        explanation_id=explanation_id,
        kind="ExplanationArchived",
        payload={"reason": "done"},
        recorded_at=_NOW + timedelta(seconds=1),
    )
    history = repository.list_explanation_history(explanation_id)
    assert [h.kind for h in history] == ["ExplanationPublished", "ExplanationArchived"]


def test_list_explanation_history_empty_for_fresh_explanation() -> None:
    explanation_id = _insert_explanation()
    assert repository.list_explanation_history(explanation_id) == ()


# --- ExplanationSection -------------------------------------------------


def _insert_section(
    *,
    explanation_id: str | None = None,
    section_id: str | None = None,
    section_type: str = "summary",
    content: dict[str, str] | None = None,
) -> tuple[str, str]:
    resolved_explanation_id = explanation_id or _insert_explanation()
    resolved_section_id = section_id or _id("section")
    repository.insert_explanation_section(
        explanation_section_id=resolved_section_id,
        explanation_id=resolved_explanation_id,
        section_type=section_type,
        content=content or {"text": "hello"},
        created_at=_NOW,
    )
    return resolved_explanation_id, resolved_section_id


def test_insert_explanation_section_creates_row() -> None:
    _, section_id = _insert_section()
    section = repository.assemble_explanation_section(section_id)
    assert section.section_type == "summary"
    assert section.content == {"text": "hello"}


def test_insert_explanation_section_rejects_invalid_section_type() -> None:
    with pytest.raises(ValueError, match="section_type"):
        repository.insert_explanation_section(
            explanation_section_id=_id(),
            explanation_id=_id(),
            section_type="not_a_section",
            content={"a": "b"},
            created_at=_NOW,
        )


def test_insert_explanation_section_rejects_empty_content() -> None:
    with pytest.raises(ValueError, match="content"):
        repository.insert_explanation_section(
            explanation_section_id=_id(),
            explanation_id=_id(),
            section_type="summary",
            content={},
            created_at=_NOW,
        )


def test_insert_explanation_section_rejects_duplicate_id() -> None:
    _, section_id = _insert_section()
    with pytest.raises(repository.DuplicateExplanationSectionError):
        repository.insert_explanation_section(
            explanation_section_id=section_id,
            explanation_id=_id(),
            section_type="summary",
            content={"a": "b"},
            created_at=_NOW,
        )


def test_insert_explanation_section_rejects_naive_created_at() -> None:
    with pytest.raises(ValueError):
        repository.insert_explanation_section(
            explanation_section_id=_id(),
            explanation_id=_id(),
            section_type="summary",
            content={"a": "b"},
            created_at=datetime(2026, 1, 1),
        )


def test_get_explanation_section_row_returns_none_for_unknown_id() -> None:
    assert repository.get_explanation_section_row(_id("unknown")) is None


def test_assemble_explanation_section_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        repository.assemble_explanation_section(_id("unknown"))


def test_list_sections_for_explanation_returns_all_sections() -> None:
    explanation_id = _insert_explanation()
    _insert_section(explanation_id=explanation_id, section_type="summary")
    _insert_section(explanation_id=explanation_id, section_type="confidence")
    sections = repository.list_sections_for_explanation(explanation_id)
    assert {s.section_type for s in sections} == {"summary", "confidence"}


def test_list_sections_for_explanation_empty_for_unknown_explanation() -> None:
    assert repository.list_sections_for_explanation(_id("unknown")) == ()


# --- ExplanationEvidence -------------------------------------------------


def _insert_evidence(
    *,
    explanation_id: str | None = None,
    evidence_id: str | None = None,
    analysis_type: str = "correlation",
    analysis_reference: str = "ref-1",
    contribution_score: Decimal | None = None,
) -> tuple[str, str]:
    resolved_explanation_id = explanation_id or _insert_explanation()
    resolved_evidence_id = evidence_id or _id("evidence")
    contribution_score = (
        contribution_score if contribution_score is not None else D("0.5")
    )
    repository.insert_explanation_evidence(
        explanation_evidence_id=resolved_evidence_id,
        explanation_id=resolved_explanation_id,
        analysis_type=analysis_type,
        analysis_reference=analysis_reference,
        contribution_score=contribution_score,
        created_at=_NOW,
    )
    return resolved_explanation_id, resolved_evidence_id


def test_insert_explanation_evidence_creates_row() -> None:
    _, evidence_id = _insert_evidence()
    evidence = repository.assemble_explanation_evidence(evidence_id)
    assert evidence.analysis_type == "correlation"
    assert evidence.analysis_reference == "ref-1"
    assert evidence.contribution_score == D("0.5")


def test_insert_explanation_evidence_rejects_blank_analysis_type() -> None:
    with pytest.raises(ValueError, match="analysis_type"):
        repository.insert_explanation_evidence(
            explanation_evidence_id=_id(),
            explanation_id=_id(),
            analysis_type=" ",
            analysis_reference="ref",
            contribution_score=D("0.5"),
            created_at=_NOW,
        )


def test_insert_explanation_evidence_rejects_blank_analysis_reference() -> None:
    with pytest.raises(ValueError, match="analysis_reference"):
        repository.insert_explanation_evidence(
            explanation_evidence_id=_id(),
            explanation_id=_id(),
            analysis_type="correlation",
            analysis_reference=" ",
            contribution_score=D("0.5"),
            created_at=_NOW,
        )


@pytest.mark.parametrize("score", [D("-0.01"), D("1.01")])
def test_insert_explanation_evidence_rejects_out_of_range_contribution_score(
    score: Decimal,
) -> None:
    with pytest.raises(ValueError, match="contribution_score"):
        repository.insert_explanation_evidence(
            explanation_evidence_id=_id(),
            explanation_id=_id(),
            analysis_type="correlation",
            analysis_reference="ref",
            contribution_score=score,
            created_at=_NOW,
        )


def test_insert_explanation_evidence_accepts_boundary_scores() -> None:
    repository.insert_explanation_evidence(
        explanation_evidence_id=_id(),
        explanation_id=_id(),
        analysis_type="correlation",
        analysis_reference="ref",
        contribution_score=D("0"),
        created_at=_NOW,
    )
    repository.insert_explanation_evidence(
        explanation_evidence_id=_id(),
        explanation_id=_id(),
        analysis_type="correlation",
        analysis_reference="ref",
        contribution_score=D("1"),
        created_at=_NOW,
    )


def test_insert_explanation_evidence_rejects_duplicate_id() -> None:
    _, evidence_id = _insert_evidence()
    with pytest.raises(repository.DuplicateExplanationEvidenceError):
        repository.insert_explanation_evidence(
            explanation_evidence_id=evidence_id,
            explanation_id=_id(),
            analysis_type="correlation",
            analysis_reference="ref",
            contribution_score=D("0.5"),
            created_at=_NOW,
        )


def test_insert_explanation_evidence_rejects_naive_created_at() -> None:
    with pytest.raises(ValueError):
        repository.insert_explanation_evidence(
            explanation_evidence_id=_id(),
            explanation_id=_id(),
            analysis_type="correlation",
            analysis_reference="ref",
            contribution_score=D("0.5"),
            created_at=datetime(2026, 1, 1),
        )


def test_get_explanation_evidence_row_returns_none_for_unknown_id() -> None:
    assert repository.get_explanation_evidence_row(_id("unknown")) is None


def test_assemble_explanation_evidence_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        repository.assemble_explanation_evidence(_id("unknown"))


def test_list_evidence_for_explanation_returns_all_rows() -> None:
    explanation_id = _insert_explanation()
    _insert_evidence(explanation_id=explanation_id, analysis_reference="ref-a")
    _insert_evidence(explanation_id=explanation_id, analysis_reference="ref-b")
    evidence = repository.list_evidence_for_explanation(explanation_id)
    assert {e.analysis_reference for e in evidence} == {"ref-a", "ref-b"}


def test_list_evidence_for_explanation_empty_for_unknown_explanation() -> None:
    assert repository.list_evidence_for_explanation(_id("unknown")) == ()


# --- additional coverage -------------------------------------------------


def test_list_explanations_by_edge_excludes_opportunity_target_with_same_id() -> None:
    shared_id = _id("shared")
    _insert_explanation(target_type="opportunity", target_id=shared_id)
    assert repository.list_explanations_by_edge(shared_id) == ()


def test_list_explanations_by_task_excludes_edge_target_with_same_id() -> None:
    shared_id = _id("shared")
    _insert_explanation(target_type="edge", target_id=shared_id)
    assert repository.list_explanations_by_task(shared_id) == ()


def test_list_all_explanations_ordered_by_created_at() -> None:
    first_id = _insert_explanation(at=_NOW)
    second_id = _insert_explanation(at=_NOW + timedelta(seconds=1))
    all_ids = [e.explanation_id for e in repository.list_all_explanations()]
    assert all_ids.index(first_id) < all_ids.index(second_id)


def test_insert_explanation_accepts_every_valid_target_type() -> None:
    for target_type in ("edge", "opportunity", "research_task"):
        explanation_id = _insert_explanation(target_type=target_type)
        assert (
            repository.assemble_explanation(explanation_id).target_type == target_type
        )


def test_assemble_explanation_preserves_target_status_at_generation() -> None:
    explanation_id = _insert_explanation(target_status_at_generation="weakening")
    assert (
        repository.assemble_explanation(explanation_id).target_status_at_generation
        == "weakening"
    )


def test_get_current_explanation_for_target_scoped_to_target_type() -> None:
    shared_id = _id("shared")
    _insert_explanation(target_type="edge", target_id=shared_id)
    assert (
        repository.get_current_explanation_for_target("opportunity", shared_id) is None
    )


def test_list_sections_for_explanation_ordered_by_section_id() -> None:
    explanation_id = _insert_explanation()
    _, id_a = _insert_section(explanation_id=explanation_id, section_type="summary")
    _, id_b = _insert_section(explanation_id=explanation_id, section_type="confidence")
    sections = repository.list_sections_for_explanation(explanation_id)
    assert [s.explanation_section_id for s in sections] == sorted([id_a, id_b])


def test_insert_explanation_section_accepts_every_valid_section_type() -> None:
    for section_type in (
        "summary",
        "evidence",
        "health",
        "ranking",
        "scheduling",
        "historical_changes",
        "confidence",
    ):
        _, section_id = _insert_section(section_type=section_type, content={"x": "1"})
        assert (
            repository.assemble_explanation_section(section_id).section_type
            == section_type
        )


def test_evidence_and_sections_are_scoped_to_their_own_explanation() -> None:
    explanation_a = _insert_explanation()
    explanation_b = _insert_explanation()
    _insert_section(explanation_id=explanation_a, section_type="summary")
    _insert_evidence(explanation_id=explanation_b)
    assert len(repository.list_sections_for_explanation(explanation_a)) == 1
    assert len(repository.list_sections_for_explanation(explanation_b)) == 0
    assert len(repository.list_evidence_for_explanation(explanation_b)) == 1
    assert len(repository.list_evidence_for_explanation(explanation_a)) == 0


def test_duplicate_explanation_error_is_a_value_error() -> None:
    explanation_id = _insert_explanation()
    with pytest.raises(ValueError):
        repository.insert_explanation(
            explanation_id=explanation_id,
            target_type="edge",
            target_id="another",
            version=1,
            target_status_at_generation="active",
            created_at=_NOW,
        )
