"""`generate_explanation` -- the sole creation entry point this
milestone's own Repositories list names "Register Explanation" (`docs/65`
§5.2, ADR-0049). Reads every fact-bearing section directly from the
corresponding sibling via `facts.py` -- never a caller-supplied summary
for Health/Ranking/Scheduling. The sole caller-supplied input is
Evidence contribution weighting (`EvidenceInput`), since judging what an
analysis reference contributed is an editorial call this module cannot
derive without performing the very analytics its own instruction
forbids (ADR-0049 Context).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.common.time import require_utc
from aurum_core.research.explainability import (
    comparison,
    events,
    facts,
    repository,
    sections,
)
from aurum_core.research.explainability.lifecycle import (
    ALL_EXPLANATION_TARGET_TYPES,
    ExplanationTargetType,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class EvidenceInput:
    analysis_type: str
    analysis_reference: str
    contribution_score: Decimal


def _validate_evidence(evidence: Sequence[EvidenceInput]) -> None:
    for item in evidence:
        if not item.analysis_type.strip():
            raise ValueError("evidence analysis_type must be a non-empty string")
        if not item.analysis_reference.strip():
            raise ValueError("evidence analysis_reference must be a non-empty string")
        if not (Decimal(0) <= item.contribution_score <= Decimal(1)):
            raise ValueError(
                f"evidence contribution_score must be in [0, 1], got "
                f"{item.contribution_score}"
            )


def generate_explanation(
    *,
    target_type: ExplanationTargetType,
    target_id: str,
    at: datetime,
    evidence: Sequence[EvidenceInput] = (),
    explanation_id: str | None = None,
) -> repository.Explanation:
    """`docs/65` §5.2. Raises `LookupError` if `target_id` does not
    exist against the corresponding sibling. Creates a new `Explanation`
    (status `generated`), fires `ExplanationGenerated`, and supersedes
    whichever other explanation is currently the "current" one for the
    same `(target_type, target_id)` key, if any."""
    if target_type not in ALL_EXPLANATION_TARGET_TYPES:
        raise ValueError(
            f"target_type must be one of {sorted(ALL_EXPLANATION_TARGET_TYPES)}, "
            f"got {target_type!r}"
        )
    _validate_evidence(evidence)
    require_utc(at, field_name="at")

    section_content: dict[str, dict[str, str]] = {}
    target_status: str
    if target_type == "edge":
        edge_facts = facts.gather_edge_facts(target_id)
        target_status = edge_facts.edge.status
        section_content["summary"] = sections.build_edge_summary_section(
            edge_facts.edge
        )
        if edge_facts.health is not None:
            section_content["health"] = sections.build_edge_health_section(
                edge_facts.health
            )
    elif target_type == "opportunity":
        opportunity_facts = facts.gather_opportunity_facts(target_id)
        target_status = opportunity_facts.opportunity.status
        section_content["summary"] = sections.build_opportunity_summary_section(
            opportunity_facts.opportunity
        )
        if opportunity_facts.score is not None:
            section_content["health"] = sections.build_opportunity_health_section(
                opportunity_facts.score
            )
        if opportunity_facts.ranking is not None:
            section_content["ranking"] = sections.build_ranking_section(
                opportunity_facts.ranking
            )
    else:
        task_facts = facts.gather_research_task_facts(target_id)
        target_status = task_facts.task.status
        section_content["summary"] = sections.build_research_task_summary_section(
            task_facts.task
        )
        if task_facts.schedule is not None or task_facts.execution is not None:
            section_content["scheduling"] = sections.build_scheduling_section(
                task_facts.schedule, task_facts.execution
            )

    evidence_triples = [
        (item.analysis_type, item.analysis_reference, item.contribution_score)
        for item in evidence
    ]
    if evidence_triples:
        section_content["evidence"] = sections.build_evidence_section(evidence_triples)

    # Version continues from the highest version this target has ever
    # reached, regardless of status -- `latest` may be archived/
    # superseded and still needs its own number never reused. `prior`
    # (the "current" one, if any) is the one this generation supersedes
    # and diffs against -- the two need not be the same row (ADR-0049
    # Context: a manually-archived explanation leaves no "current" one).
    latest = repository.get_latest_explanation_for_target(target_type, target_id)
    version = 1 if latest is None else latest.version + 1
    prior = repository.get_current_explanation_for_target(target_type, target_id)

    resolved_explanation_id = explanation_id or new_id()

    if prior is not None:
        prior_sections = {
            section.section_type: section.content
            for section in repository.list_sections_for_explanation(
                prior.explanation_id
            )
        }
        prior_evidence = [
            (e.analysis_type, e.analysis_reference, e.contribution_score)
            for e in repository.list_evidence_for_explanation(prior.explanation_id)
        ]
        built_comparison = comparison.build_comparison(
            old_explanation_id=prior.explanation_id,
            new_explanation_id=resolved_explanation_id,
            target_type=target_type,
            target_id=target_id,
            old_sections=prior_sections,
            new_sections=section_content,
            old_evidence=prior_evidence,
            new_evidence=evidence_triples,
            old_target_status=prior.target_status_at_generation,
            new_target_status=target_status,
            at=at,
        )
        section_content["historical_changes"] = (
            comparison.comparison_to_section_content(built_comparison)
        )

    applicable = sections.APPLICABLE_OPTIONAL_SECTIONS[target_type]
    present_optional = frozenset(section_content) - {"summary"}
    section_content["confidence"] = sections.build_confidence_section(
        present_optional_sections=present_optional,
        applicable_optional_sections=applicable,
    )

    repository.insert_explanation(
        explanation_id=resolved_explanation_id,
        target_type=target_type,
        target_id=target_id,
        version=version,
        target_status_at_generation=target_status,
        created_at=at,
    )
    for section_type, content in section_content.items():
        repository.insert_explanation_section(
            explanation_section_id=new_id(),
            explanation_id=resolved_explanation_id,
            section_type=section_type,
            content=content,
            created_at=at,
        )
    for item in evidence:
        repository.insert_explanation_evidence(
            explanation_evidence_id=new_id(),
            explanation_id=resolved_explanation_id,
            analysis_type=item.analysis_type,
            analysis_reference=item.analysis_reference,
            contribution_score=item.contribution_score,
            created_at=at,
        )
    events.record_event(
        explanation_id=resolved_explanation_id,
        kind="ExplanationGenerated",
        payload={
            "target_type": target_type,
            "target_id": target_id,
            "version": version,
        },
        recorded_at=at,
    )

    if prior is not None:
        events.record_event(
            explanation_id=prior.explanation_id,
            kind="ExplanationSuperseded",
            payload={"superseded_by_explanation_id": resolved_explanation_id},
            recorded_at=at,
        )

    return repository.assemble_explanation(resolved_explanation_id)
