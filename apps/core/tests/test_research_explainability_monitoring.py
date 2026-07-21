"""`research.explainability.monitoring` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research.edge_lifecycle import register_edge
from aurum_core.research.explainability.generation import (
    EvidenceInput,
    generate_explanation,
)
from aurum_core.research.explainability.lifecycle_ops import archive_explanation
from aurum_core.research.explainability.monitoring import (
    compute_age_in_days,
    compute_average_evidence_count,
    compute_average_explanation_size,
    compute_explanation_age,
    compute_explanation_count,
    compute_publication_status_distribution,
    compute_target_type_distribution,
    list_latest_explanations,
    list_most_revised_explanations,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "mon-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_edge_explanation(
    *, at: datetime = _NOW, evidence: list[EvidenceInput] | None = None
) -> tuple[str, str]:
    """Every call gets its own fresh `edge_id`, giving every explanation
    an independent supersession key -- mirrors the established
    `autonomous_orchestrator`/`opportunity_ranking` monitoring-test
    discipline of never sharing a key across "before/after" delta
    assertions."""
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=at)
    explanation = generate_explanation(
        target_type="edge", target_id=edge_id, at=at, evidence=evidence or ()
    )
    return edge_id, explanation.explanation_id


# --- compute_age_in_days -------------------------------------------------


def test_compute_age_in_days_exact_one_day() -> None:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    at = datetime(2026, 1, 2, tzinfo=UTC)
    assert compute_age_in_days(start=start, at=at) == D(1)


def test_compute_age_in_days_zero_for_identical_timestamps() -> None:
    assert compute_age_in_days(start=_NOW, at=_NOW) == D(0)


def test_compute_age_in_days_fractional() -> None:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    at = start + timedelta(hours=12)
    assert compute_age_in_days(start=start, at=at) == D("0.5")


# --- compute_explanation_count -------------------------------------------------


def test_compute_explanation_count_reflects_a_known_generation() -> None:
    before = compute_explanation_count()
    _new_edge_explanation()
    after = compute_explanation_count()
    assert after == before + 1


# --- list_latest_explanations -------------------------------------------------


def test_list_latest_explanations_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        list_latest_explanations(0)


def test_list_latest_explanations_respects_limit() -> None:
    _new_edge_explanation()
    _new_edge_explanation()
    result = list_latest_explanations(1)
    assert len(result) == 1


def test_list_latest_explanations_includes_a_freshly_generated_one() -> None:
    _, explanation_id = _new_edge_explanation()
    result = list_latest_explanations(100_000)
    assert any(e.explanation_id == explanation_id for e in result)


def test_list_latest_explanations_ordered_by_created_at_descending() -> None:
    _, first_id = _new_edge_explanation(at=_NOW)
    _, second_id = _new_edge_explanation(at=_NOW + timedelta(seconds=1))
    result = list_latest_explanations(100_000)
    ids = [e.explanation_id for e in result]
    assert ids.index(second_id) < ids.index(first_id)


# --- list_most_revised_explanations -------------------------------------------------


def test_list_most_revised_explanations_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        list_most_revised_explanations(0)


def test_list_most_revised_explanations_ranks_multi_version_target_higher() -> None:
    single_edge_id, _ = _new_edge_explanation(at=_NOW)
    multi_edge_id, first_explanation_id = _new_edge_explanation(
        at=_NOW + timedelta(seconds=1)
    )
    archive_explanation(
        explanation_id=first_explanation_id,
        at=_NOW + timedelta(seconds=2),
        reason="regenerate",
    )
    generate_explanation(
        target_type="edge", target_id=multi_edge_id, at=_NOW + timedelta(seconds=3)
    )

    result = list_most_revised_explanations(100_000)
    ranked_ids = [(r.target_type, r.target_id) for r in result]
    multi_index = ranked_ids.index(("edge", multi_edge_id))
    single_index = ranked_ids.index(("edge", single_edge_id))
    assert multi_index < single_index


def test_list_most_revised_explanations_reports_correct_latest_version() -> None:
    edge_id, first_id = _new_edge_explanation(at=_NOW)
    archive_explanation(
        explanation_id=first_id, at=_NOW + timedelta(seconds=1), reason="x"
    )
    generate_explanation(
        target_type="edge", target_id=edge_id, at=_NOW + timedelta(seconds=2)
    )
    result = list_most_revised_explanations(100_000)
    matching = [r for r in result if r.target_type == "edge" and r.target_id == edge_id]
    assert len(matching) == 1
    assert matching[0].latest_version == 2


# --- compute_average_evidence_count -------------------------------------------------


def test_compute_average_evidence_count_none_or_positive() -> None:
    result = compute_average_evidence_count()
    assert result is None or result > D(0)


def test_compute_average_evidence_count_reflects_known_evidence() -> None:
    _new_edge_explanation(
        evidence=[
            EvidenceInput(
                analysis_type="correlation",
                analysis_reference="ref-a",
                contribution_score=D("0.5"),
            ),
            EvidenceInput(
                analysis_type="regime",
                analysis_reference="ref-b",
                contribution_score=D("0.5"),
            ),
        ]
    )
    result = compute_average_evidence_count()
    assert result is not None
    assert result > D(0)


# --- compute_average_explanation_size -------------------------------------------------


def test_compute_average_explanation_size_at_least_one() -> None:
    """Every explanation has at least a `summary` section, so once any
    explanation exists, the mean size can never be below `1`."""
    _new_edge_explanation()
    result = compute_average_explanation_size()
    assert result is not None
    assert result >= D(1)


# --- compute_explanation_age -------------------------------------------------


def test_compute_explanation_age_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        compute_explanation_age(_id("unknown"), _NOW)


def test_compute_explanation_age_reflects_known_elapsed_time() -> None:
    _, explanation_id = _new_edge_explanation(at=_NOW)
    age = compute_explanation_age(explanation_id, _NOW + timedelta(days=3))
    assert age == D(3)


def test_compute_explanation_age_zero_at_generation_time() -> None:
    _, explanation_id = _new_edge_explanation(at=_NOW)
    assert compute_explanation_age(explanation_id, _NOW) == D(0)


# --- compute_publication_status_distribution -------------------------------------------------


def test_compute_publication_status_distribution_reflects_a_known_generation() -> None:
    before = compute_publication_status_distribution().get("generated", 0)
    _new_edge_explanation()
    after = compute_publication_status_distribution().get("generated", 0)
    assert after == before + 1


def test_compute_publication_status_distribution_reflects_a_known_archival() -> None:
    before = compute_publication_status_distribution().get("archived", 0)
    _, explanation_id = _new_edge_explanation()
    archive_explanation(explanation_id=explanation_id, at=_NOW, reason="test")
    after = compute_publication_status_distribution().get("archived", 0)
    assert after == before + 1


# --- compute_target_type_distribution -------------------------------------------------


def test_compute_target_type_distribution_reflects_a_known_edge_target() -> None:
    before = compute_target_type_distribution().get("edge", 0)
    _new_edge_explanation()
    after = compute_target_type_distribution().get("edge", 0)
    assert after == before + 1


# --- additional coverage -------------------------------------------------


def test_compute_age_in_days_never_negative_for_forward_time() -> None:
    start = _NOW
    at = _NOW + timedelta(minutes=90)
    assert compute_age_in_days(start=start, at=at) == D(90) / D(1440)


def test_compute_explanation_count_never_decreases() -> None:
    first = compute_explanation_count()
    _new_edge_explanation()
    second = compute_explanation_count()
    assert second >= first


def test_list_most_revised_explanations_returns_at_most_limit_entries() -> None:
    _new_edge_explanation()
    _new_edge_explanation()
    result = list_most_revised_explanations(1)
    assert len(result) <= 1


def test_compute_average_explanation_size_none_only_when_no_explanations_ever_exist() -> (
    None
):
    """A conservative structural check: once this test suite has run at
    all, at least one explanation exists somewhere in the shared
    database, so the result must not be `None` here."""
    _new_edge_explanation()
    assert compute_average_explanation_size() is not None


def test_compute_publication_status_distribution_values_are_non_negative() -> None:
    _new_edge_explanation()
    distribution = compute_publication_status_distribution()
    assert all(count >= 0 for count in distribution.values())
