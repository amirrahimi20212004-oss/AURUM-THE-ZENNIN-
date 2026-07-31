"""The research intelligence pipeline stage order (`docs/76` §13,
ADR-0060).

**No schema, no persisted event log.** "Continuously observe markets"
and "schedule research work" resolve to this fixed, ten-stage pipeline
order every run passes through identically, and the complete set of
intermediate results `engine.ResearchIntelligenceResult` retains -- the
identical schema-less resolution `hypothesis_generation.__init__`,
`edge_intelligence.__init__` and `validation_intelligence.lifecycle`
already reached for the same class of wording (ADR-0060 Context).
"""

from typing import Literal, get_args

ResearchIntelligenceStage = Literal[
    "received",
    "patterns_discovered",
    "relationships_discovered",
    "regimes_discovered",
    "anomalies_detected",
    "features_discovered",
    "concepts_extracted",
    "opportunities_generated",
    "ranked",
    "explained",
    "published",
]
ALL_RESEARCH_INTELLIGENCE_STAGES: frozenset[str] = frozenset(
    get_args(ResearchIntelligenceStage)
)

RESEARCH_INTELLIGENCE_STAGE_ORDER: tuple[ResearchIntelligenceStage, ...] = (
    "received",
    "patterns_discovered",
    "relationships_discovered",
    "regimes_discovered",
    "anomalies_detected",
    "features_discovered",
    "concepts_extracted",
    "opportunities_generated",
    "ranked",
    "explained",
    "published",
)


def stage_index(stage: ResearchIntelligenceStage) -> int:
    """`docs/76` §13. The stage's fixed position -- `0` is `received`,
    the last index is `published`. Raises `ValueError` for a stage
    outside `ResearchIntelligenceStage`, the same "fail loudly" rule
    every other lookup in this package follows."""
    return RESEARCH_INTELLIGENCE_STAGE_ORDER.index(stage)
