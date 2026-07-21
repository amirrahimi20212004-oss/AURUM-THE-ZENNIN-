"""Deterministic explanation comparison (`docs/65` §5.5, ADR-0049) --
pure, read-only, never persisted as its own table. `build_comparison`
is the single shared diff implementation: `compare_explanations` (the
public API) loads both sides from the repository first; `generation.py`
already holds its own new, not-yet-persisted sections/evidence in
memory and only loads the *prior* explanation's own already-persisted
data to diff against -- both paths converge on the same function
(ADR-0049 Context).

`Decimal` parsing failures (a section value that is not a numeric
string, e.g. `execution_outcome`) are skipped, never raised -- content
dicts intentionally mix numeric and non-numeric fields (`docs/65` §5.3).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation

from aurum_core.research.explainability import repository

_SCORE_SECTION_BY_TARGET_TYPE: dict[str, tuple[str, str]] = {
    "edge": ("health", "health_score"),
    "opportunity": ("ranking", "overall_score"),
    "research_task": ("scheduling", "priority_score"),
}
_OPPORTUNITY_SCORE_FALLBACK: tuple[str, str] = ("health", "overall_score")


@dataclass(frozen=True, slots=True, kw_only=True)
class ExplanationComparison:
    old_explanation_id: str
    new_explanation_id: str
    target_type: str
    target_id: str
    score_changes: dict[str, Decimal]
    health_changes: dict[str, Decimal]
    ranking_changes: dict[str, Decimal]
    lifecycle_transitions: tuple[str, str]
    new_evidence: tuple[str, ...]
    removed_evidence: tuple[str, ...]
    scheduling_changes: dict[str, Decimal]
    compared_at: datetime


def _try_decimal(value: str) -> Decimal | None:
    try:
        return Decimal(value)
    except InvalidOperation:
        return None


def _section_numeric_diff(
    old_content: Mapping[str, str] | None, new_content: Mapping[str, str] | None
) -> dict[str, Decimal]:
    if old_content is None or new_content is None:
        return {}
    changes: dict[str, Decimal] = {}
    for key in sorted(set(old_content) & set(new_content)):
        old_value = _try_decimal(old_content[key])
        new_value = _try_decimal(new_content[key])
        if old_value is None or new_value is None:
            continue
        delta = new_value - old_value
        if delta != Decimal(0):
            changes[key] = delta
    return changes


def _top_line_score(
    sections: Mapping[str, Mapping[str, str]], target_type: str
) -> Decimal | None:
    section_type, key = _SCORE_SECTION_BY_TARGET_TYPE[target_type]
    section = sections.get(section_type)
    if section is not None and key in section:
        return _try_decimal(section[key])
    if target_type == "opportunity":
        fallback_type, fallback_key = _OPPORTUNITY_SCORE_FALLBACK
        fallback = sections.get(fallback_type)
        if fallback is not None and fallback_key in fallback:
            return _try_decimal(fallback[fallback_key])
    return None


def build_comparison(
    *,
    old_explanation_id: str,
    new_explanation_id: str,
    target_type: str,
    target_id: str,
    old_sections: Mapping[str, Mapping[str, str]],
    new_sections: Mapping[str, Mapping[str, str]],
    old_evidence: Sequence[tuple[str, str, Decimal]],
    new_evidence: Sequence[tuple[str, str, Decimal]],
    old_target_status: str,
    new_target_status: str,
    at: datetime,
) -> ExplanationComparison:
    score_changes: dict[str, Decimal] = {}
    old_score = _top_line_score(old_sections, target_type)
    new_score = _top_line_score(new_sections, target_type)
    if old_score is not None and new_score is not None and old_score != new_score:
        score_changes["score"] = new_score - old_score

    old_evidence_refs = {reference for _, reference, _ in old_evidence}
    new_evidence_refs = {reference for _, reference, _ in new_evidence}

    return ExplanationComparison(
        old_explanation_id=old_explanation_id,
        new_explanation_id=new_explanation_id,
        target_type=target_type,
        target_id=target_id,
        score_changes=score_changes,
        health_changes=_section_numeric_diff(
            old_sections.get("health"), new_sections.get("health")
        ),
        ranking_changes=_section_numeric_diff(
            old_sections.get("ranking"), new_sections.get("ranking")
        ),
        lifecycle_transitions=(old_target_status, new_target_status),
        new_evidence=tuple(sorted(new_evidence_refs - old_evidence_refs)),
        removed_evidence=tuple(sorted(old_evidence_refs - new_evidence_refs)),
        scheduling_changes=_section_numeric_diff(
            old_sections.get("scheduling"), new_sections.get("scheduling")
        ),
        compared_at=at,
    )


def comparison_to_section_content(comparison: ExplanationComparison) -> dict[str, str]:
    """`docs/65` §5.2: serializes an `ExplanationComparison` into the
    `historical_changes` section's own content, reused identically by
    `generate_explanation` and by any caller inspecting a persisted
    comparison-derived section."""
    content: dict[str, str] = {
        "old_explanation_id": comparison.old_explanation_id,
        "new_explanation_id": comparison.new_explanation_id,
        "lifecycle_transition_from": comparison.lifecycle_transitions[0],
        "lifecycle_transition_to": comparison.lifecycle_transitions[1],
        "new_evidence_count": str(len(comparison.new_evidence)),
        "removed_evidence_count": str(len(comparison.removed_evidence)),
    }
    for key, value in comparison.score_changes.items():
        content[f"score_change_{key}"] = str(value)
    for key, value in comparison.health_changes.items():
        content[f"health_change_{key}"] = str(value)
    for key, value in comparison.ranking_changes.items():
        content[f"ranking_change_{key}"] = str(value)
    for key, value in comparison.scheduling_changes.items():
        content[f"scheduling_change_{key}"] = str(value)
    return content


def compare_explanations(
    old_explanation_id: str, new_explanation_id: str, at: datetime
) -> ExplanationComparison:
    """`docs/65` §5.5, ADR-0049 Decision: pure, read-only, requires both
    explanations to already exist and share the same `(target_type,
    target_id)`."""
    old = repository.assemble_explanation(old_explanation_id)
    new = repository.assemble_explanation(new_explanation_id)
    if old.target_type != new.target_type or old.target_id != new.target_id:
        raise ValueError(
            "compare_explanations requires both explanations to share the same "
            "(target_type, target_id)"
        )

    old_sections = {
        section.section_type: section.content
        for section in repository.list_sections_for_explanation(old_explanation_id)
    }
    new_sections = {
        section.section_type: section.content
        for section in repository.list_sections_for_explanation(new_explanation_id)
    }
    old_evidence = [
        (e.analysis_type, e.analysis_reference, e.contribution_score)
        for e in repository.list_evidence_for_explanation(old_explanation_id)
    ]
    new_evidence = [
        (e.analysis_type, e.analysis_reference, e.contribution_score)
        for e in repository.list_evidence_for_explanation(new_explanation_id)
    ]

    return build_comparison(
        old_explanation_id=old_explanation_id,
        new_explanation_id=new_explanation_id,
        target_type=old.target_type,
        target_id=old.target_id,
        old_sections=old_sections,
        new_sections=new_sections,
        old_evidence=old_evidence,
        new_evidence=new_evidence,
        old_target_status=old.target_status_at_generation,
        new_target_status=new.target_status_at_generation,
        at=at,
    )
