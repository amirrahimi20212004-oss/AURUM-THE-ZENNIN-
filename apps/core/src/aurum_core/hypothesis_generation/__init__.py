"""Autonomous Hypothesis Generation Engine (Milestone 56, ADR-0058,
`docs/74`).

Generates, ranks and explains candidate investment hypotheses from
market observations, research outputs and existing knowledge.

**It only generates candidates.** It never executes trades, never
mutates portfolio state, never automatically promotes a hypothesis, and
never performs presentation. A generated hypothesis is a proposal that
has, by construction, been tested by nothing.

**Modular by layer.** Each capability -- pattern discovery, relationship
discovery, hypothesis generation, scoring, ranking, duplicate detection,
queueing, explanation -- is a self-contained module, and the dependency
order is strictly one-directional (see `engine.py`). A future anomaly
detection, feature discovery or research planning capability plugs in as
a sibling stage without modifying the ones already here.

**Deterministic.** No randomness, no UUID4, no clock reads, no hidden
mutable state, no nondeterministic ordering -- each enforced by
AST-level regression tests.
"""

from aurum_core.hypothesis_generation.duplicates import (
    ALL_DUPLICATE_RELATIONS,
    MIN_OVERLAP,
    RELATION_ORDER,
    DuplicateFinding,
    DuplicateRelation,
    MergeRecommendation,
    compare_hypotheses,
    contradictions,
    detect_duplicates,
    findings_of_relation,
    recommend_merges,
)
from aurum_core.hypothesis_generation.engine import (
    GenerationResult,
    analyse,
    average_score,
    summarise,
)
from aurum_core.hypothesis_generation.explanation import (
    HypothesisExplanation,
    explain_hypothesis,
    explain_ranked_hypotheses,
)
from aurum_core.hypothesis_generation.hypotheses import (
    ALL_EXPECTED_DIRECTIONS,
    ALL_HOLDING_PERIODS,
    CandidateHypothesis,
    ExpectedDirection,
    HoldingPeriod,
    compute_confidence,
    generate_hypotheses,
    generate_hypothesis,
)
from aurum_core.hypothesis_generation.identifiers import (
    derive_hypothesis_id,
    derive_pattern_id,
    derive_queue_entry_id,
    derive_relationship_id,
)
from aurum_core.hypothesis_generation.observations import (
    ALL_OBSERVATION_DIRECTIONS,
    ALL_OBSERVATION_DOMAINS,
    DOMAIN_ORDER,
    InvalidObservationError,
    MarketObservation,
    ObservationDirection,
    ObservationDomain,
    UnknownObservationDomainError,
    assets_referenced,
    observations_in_domain,
    regimes_referenced,
    sources_referenced,
    subjects_in_domain,
    validate_observation,
    validate_observations,
)
from aurum_core.hypothesis_generation.patterns import (
    ALL_PATTERN_KINDS,
    MIN_SUPPORT,
    PATTERN_KIND_ORDER,
    Pattern,
    PatternKind,
    discover_patterns,
    find_co_occurrences,
    find_concentrations,
    find_divergences,
    find_regime_associations,
    patterns_of_kind,
)
from aurum_core.hypothesis_generation.queue import (
    ResearchQueue,
    ResearchQueueEntry,
    UnknownDatasetDomainError,
    build_queue_entry,
    build_research_queue,
    required_datasets,
    validation_plan,
)
from aurum_core.hypothesis_generation.ranking import (
    RankedHypothesis,
    rank_hypotheses,
    score_hypothesis,
    top_hypotheses,
)
from aurum_core.hypothesis_generation.relationships import (
    ALL_RELATIONSHIP_FORMS,
    RELATIONSHIP_FORM_ORDER,
    CandidateRelationship,
    RelationshipForm,
    build_co_movement_relationships,
    build_divergence_relationships,
    build_regime_relationships,
    build_sequence_relationships,
    discover_relationships,
    relationships_of_form,
)
from aurum_core.hypothesis_generation.scoring import (
    InvalidScoreComponentError,
    ScoreBreakdown,
    ScoreComponent,
    combine,
    explain_breakdown,
    make_component,
    ratio,
)

__all__ = [
    "ALL_DUPLICATE_RELATIONS",
    "ALL_EXPECTED_DIRECTIONS",
    "ALL_HOLDING_PERIODS",
    "ALL_OBSERVATION_DIRECTIONS",
    "ALL_OBSERVATION_DOMAINS",
    "ALL_PATTERN_KINDS",
    "ALL_RELATIONSHIP_FORMS",
    "DOMAIN_ORDER",
    "MIN_OVERLAP",
    "MIN_SUPPORT",
    "PATTERN_KIND_ORDER",
    "RELATIONSHIP_FORM_ORDER",
    "RELATION_ORDER",
    "CandidateHypothesis",
    "CandidateRelationship",
    "DuplicateFinding",
    "DuplicateRelation",
    "ExpectedDirection",
    "GenerationResult",
    "HoldingPeriod",
    "HypothesisExplanation",
    "InvalidObservationError",
    "InvalidScoreComponentError",
    "MarketObservation",
    "MergeRecommendation",
    "ObservationDirection",
    "ObservationDomain",
    "Pattern",
    "PatternKind",
    "RankedHypothesis",
    "RelationshipForm",
    "ResearchQueue",
    "ResearchQueueEntry",
    "ScoreBreakdown",
    "ScoreComponent",
    "UnknownDatasetDomainError",
    "UnknownObservationDomainError",
    "analyse",
    "assets_referenced",
    "average_score",
    "build_co_movement_relationships",
    "build_divergence_relationships",
    "build_queue_entry",
    "build_regime_relationships",
    "build_research_queue",
    "build_sequence_relationships",
    "combine",
    "compare_hypotheses",
    "compute_confidence",
    "contradictions",
    "derive_hypothesis_id",
    "derive_pattern_id",
    "derive_queue_entry_id",
    "derive_relationship_id",
    "detect_duplicates",
    "discover_patterns",
    "discover_relationships",
    "explain_breakdown",
    "explain_hypothesis",
    "explain_ranked_hypotheses",
    "find_co_occurrences",
    "find_concentrations",
    "find_divergences",
    "find_regime_associations",
    "findings_of_relation",
    "generate_hypotheses",
    "generate_hypothesis",
    "make_component",
    "observations_in_domain",
    "patterns_of_kind",
    "rank_hypotheses",
    "ratio",
    "recommend_merges",
    "regimes_referenced",
    "relationships_of_form",
    "required_datasets",
    "score_hypothesis",
    "sources_referenced",
    "subjects_in_domain",
    "summarise",
    "top_hypotheses",
    "validate_observation",
    "validate_observations",
    "validation_plan",
]
