"""research.explainability -- the Explainability Engine (Milestone 47,
ADR-0049). **Extends** the existing `research` schema/role (Milestone 3
onward) -- a fourth subpackage alongside its own siblings `edge_lifecycle`
(Milestone 44), `opportunity_ranking` (Milestone 45), and
`autonomous_orchestrator` (Milestone 46) -- no new bounded context. See
the top-level `aurum_core.research` README for full status.

**This subpackage produces deterministic, immutable explanations for
research decisions**: why an edge was created or is still active, why an
opportunity received its ranking, why a research task was scheduled,
what evidence contributed most, and what changed since the previous
evaluation. It explains research decisions. It performs no analytics,
ranks no opportunities, schedules no research, and executes no
workflow. No ML, no AI, no LLM, no natural-language generation, no
probabilistic reasoning anywhere in this module.

The first subpackage in this arc to integrate with all three sibling
subpackages simultaneously (`edge_lifecycle`, `opportunity_ranking`,
`autonomous_orchestrator`), and the first whose every sibling
integration is strictly read-only (`assemble_*`/`get_*`/`list_*` only,
never a mutator) -- the structural expression of "explanations describe
decisions, they never make them." A repository-wide naming-collision
search found only one unrelated code comment, so this milestone
required no disambiguation, unlike `edge_lifecycle`'s collision against
`aurum_core.edge` or `autonomous_orchestrator`'s three-way collision
against `research_scheduler`/`research_orchestrator`. See ADR-0049
Context for the full disclosure.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.research.edge_lifecycle import KNOWN_ANALYSIS_TYPES
from aurum_core.research.explainability.comparison import (
    ExplanationComparison,
    build_comparison,
    compare_explanations,
    comparison_to_section_content,
)
from aurum_core.research.explainability.events import (
    ExplanationArchived,
    ExplanationGenerated,
    ExplanationPublished,
    ExplanationSuperseded,
)
from aurum_core.research.explainability.facts import (
    EdgeFacts,
    OpportunityFacts,
    ResearchTaskFacts,
    gather_edge_facts,
    gather_opportunity_facts,
    gather_research_task_facts,
)
from aurum_core.research.explainability.generation import (
    EvidenceInput,
    generate_explanation,
)
from aurum_core.research.explainability.lifecycle import (
    ALL_EXPLANATION_EVENT_KINDS,
    ALL_EXPLANATION_SECTION_TYPES,
    ALL_EXPLANATION_STATUSES,
    ALL_EXPLANATION_TARGET_TYPES,
    ExplanationEventKind,
    ExplanationLifecycleError,
    ExplanationSectionType,
    ExplanationStatus,
    ExplanationTargetType,
    is_valid_explanation_section_type,
    is_valid_explanation_status,
    is_valid_explanation_target_type,
)
from aurum_core.research.explainability.lifecycle_ops import (
    archive_explanation,
    publish_explanation,
)
from aurum_core.research.explainability.monitoring import (
    MostRevisedTarget,
    compute_average_evidence_count,
    compute_average_explanation_size,
    compute_explanation_age,
    compute_explanation_count,
    compute_publication_status_distribution,
    compute_target_type_distribution,
    list_latest_explanations,
    list_most_revised_explanations,
)
from aurum_core.research.explainability.repository import (
    DuplicateExplanationError,
    DuplicateExplanationEvidenceError,
    DuplicateExplanationSectionError,
    Explanation,
    ExplanationEvidence,
    ExplanationHistory,
    ExplanationSection,
    assemble_explanation,
    assemble_explanation_evidence,
    assemble_explanation_section,
    get_current_explanation_for_target,
    get_explanation_by_version,
    get_explanation_evidence_row,
    get_explanation_row,
    get_explanation_section_row,
    get_latest_explanation_for_target,
    list_all_explanations,
    list_archived_explanations,
    list_evidence_for_explanation,
    list_explanation_history,
    list_explanations_by_edge,
    list_explanations_by_opportunity,
    list_explanations_by_status,
    list_explanations_by_target,
    list_explanations_by_task,
    list_sections_for_explanation,
)
from aurum_core.research.explainability.sections import (
    APPLICABLE_OPTIONAL_SECTIONS,
    build_confidence_section,
    build_edge_health_section,
    build_edge_summary_section,
    build_evidence_section,
    build_opportunity_health_section,
    build_opportunity_summary_section,
    build_ranking_section,
    build_research_task_summary_section,
    build_scheduling_section,
)

__all__ = [
    "ALL_EXPLANATION_EVENT_KINDS",
    "ALL_EXPLANATION_SECTION_TYPES",
    "ALL_EXPLANATION_STATUSES",
    "ALL_EXPLANATION_TARGET_TYPES",
    "APPLICABLE_OPTIONAL_SECTIONS",
    "KNOWN_ANALYSIS_TYPES",
    "DuplicateExplanationError",
    "DuplicateExplanationEvidenceError",
    "DuplicateExplanationSectionError",
    "EdgeFacts",
    "EvidenceInput",
    "Explanation",
    "ExplanationArchived",
    "ExplanationComparison",
    "ExplanationEventKind",
    "ExplanationEvidence",
    "ExplanationGenerated",
    "ExplanationHistory",
    "ExplanationLifecycleError",
    "ExplanationPublished",
    "ExplanationSection",
    "ExplanationSectionType",
    "ExplanationStatus",
    "ExplanationSuperseded",
    "ExplanationTargetType",
    "MostRevisedTarget",
    "OpportunityFacts",
    "ResearchTaskFacts",
    "archive_explanation",
    "assemble_explanation",
    "assemble_explanation_evidence",
    "assemble_explanation_section",
    "build_comparison",
    "build_confidence_section",
    "build_edge_health_section",
    "build_edge_summary_section",
    "build_evidence_section",
    "build_opportunity_health_section",
    "build_opportunity_summary_section",
    "build_ranking_section",
    "build_research_task_summary_section",
    "build_scheduling_section",
    "compare_explanations",
    "comparison_to_section_content",
    "compute_average_evidence_count",
    "compute_average_explanation_size",
    "compute_explanation_age",
    "compute_explanation_count",
    "compute_publication_status_distribution",
    "compute_target_type_distribution",
    "gather_edge_facts",
    "gather_opportunity_facts",
    "gather_research_task_facts",
    "generate_explanation",
    "get_current_explanation_for_target",
    "get_explanation_by_version",
    "get_explanation_evidence_row",
    "get_explanation_row",
    "get_explanation_section_row",
    "get_latest_explanation_for_target",
    "is_valid_explanation_section_type",
    "is_valid_explanation_status",
    "is_valid_explanation_target_type",
    "list_all_explanations",
    "list_archived_explanations",
    "list_evidence_for_explanation",
    "list_explanation_history",
    "list_explanations_by_edge",
    "list_explanations_by_opportunity",
    "list_explanations_by_status",
    "list_explanations_by_target",
    "list_explanations_by_task",
    "list_latest_explanations",
    "list_most_revised_explanations",
    "list_sections_for_explanation",
    "publish_explanation",
]
