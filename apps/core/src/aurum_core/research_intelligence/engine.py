"""The Research Intelligence Engine (`docs/76` §2/§13, ADR-0060) --
composition only. Nothing in this package imports `engine.py` back,
mirroring `hypothesis_generation.engine`'s identical role.

`discover_research` is **pure**: every input is caller-supplied
(observations, contexts, series, documents, the generation/publication
instants), no clock is read, no database is touched, nothing is
written. It runs every stage `lifecycle.RESEARCH_INTELLIGENCE_STAGE_
ORDER` names, in that fixed order, retaining every intermediate result.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.feature_mining import FeatureCategory, FeatureComputationContext
from aurum_core.research_intelligence.anomaly_detection import (
    AnomalySignal,
    detect_anomalies,
)
from aurum_core.research_intelligence.concepts import (
    ExtractedConcept,
    concepts_for_label,
    extract_concepts,
)
from aurum_core.research_intelligence.explanation import (
    ResearchExplanation,
    explain_opportunity,
)
from aurum_core.research_intelligence.feature_discovery import (
    FeatureSignal,
    discover_feature_signals,
)
from aurum_core.research_intelligence.market_inputs import (
    AnomalySeries,
    ExternalResearchDocument,
    InstrumentSeriesPair,
    RegimeWindow,
    validate_document,
)
from aurum_core.research_intelligence.opportunities import (
    ResearchOpportunity,
    opportunity_from_anomaly,
    opportunity_from_concept,
    opportunity_from_feature,
    opportunity_from_pattern,
    opportunity_from_regime,
    opportunity_from_relationship,
)
from aurum_core.research_intelligence.pattern_discovery import (
    PatternSignal,
    discover_patterns,
)
from aurum_core.research_intelligence.publishing import (
    PublishedResearchOpportunity,
    publish_research_opportunities,
)
from aurum_core.research_intelligence.ranking import (
    RankedOpportunity,
    rank_opportunities,
)
from aurum_core.research_intelligence.regime_discovery import (
    RegimeSignal,
    discover_regime_signals,
)
from aurum_core.research_intelligence.relationship_discovery import (
    RelationshipSignal,
    discover_relationships,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class PatternDiscoveryRequest:
    """One `(instrument, category, contexts)` grouping -- `discover_
    patterns` needs all three, and a run may cover several instrument/
    category combinations at once."""

    instrument: str
    category: FeatureCategory
    contexts: tuple[FeatureComputationContext, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchIntelligenceInputs:
    """Every input `discover_research` reads. Every field defaults to
    empty -- a run touching only one discovery engine supplies only
    that engine's own input, exactly `hypothesis_generation.engine
    .HypothesisGenerationInputs`'s identical "supply what you have"
    shape."""

    generated_at: datetime
    published_at: datetime | None = None
    pattern_requests: tuple[PatternDiscoveryRequest, ...] = ()
    series_pairs: tuple[InstrumentSeriesPair, ...] = ()
    regime_windows: tuple[RegimeWindow, ...] = ()
    anomaly_series: tuple[AnomalySeries, ...] = ()
    feature_contexts: tuple[FeatureComputationContext, ...] = ()
    documents: tuple[ExternalResearchDocument, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchIntelligenceResult:
    """Every intermediate result, retained -- `lifecycle` §13's own
    "track lifecycle" resolution: the complete set of results a run
    produced, not a persisted event log."""

    patterns: tuple[PatternSignal, ...]
    relationships: tuple[RelationshipSignal, ...]
    regimes: tuple[RegimeSignal, ...]
    anomalies: tuple[AnomalySignal, ...]
    features: tuple[FeatureSignal, ...]
    concepts: tuple[ExtractedConcept, ...]
    opportunities: tuple[ResearchOpportunity, ...]
    ranked: tuple[RankedOpportunity, ...]
    explanations: tuple[ResearchExplanation, ...] = ()
    published: tuple[PublishedResearchOpportunity, ...] = ()


def _discover_concept_opportunities(
    documents: tuple[ExternalResearchDocument, ...], *, generated_at: datetime
) -> tuple[tuple[ExtractedConcept, ...], tuple[ResearchOpportunity, ...]]:
    all_concepts = tuple(
        sorted(
            concept
            for document in documents
            for concept in extract_concepts(validate_document(document))
        )
    )
    labels = sorted({c.label for c in all_concepts})
    opportunities = []
    for label in labels:
        matches = tuple(sorted(concepts_for_label(all_concepts, label=label)))
        opportunities.append(
            opportunity_from_concept(
                matches[0], occurrence_count=len(matches), generated_at=generated_at
            )
        )
    return all_concepts, tuple(opportunities)


def discover_research(
    inputs: ResearchIntelligenceInputs,
) -> ResearchIntelligenceResult:
    """`docs/76` §2/§13. The full pipeline, in
    `lifecycle.RESEARCH_INTELLIGENCE_STAGE_ORDER`'s own order."""
    patterns = tuple(
        sorted(
            signal
            for request in inputs.pattern_requests
            for signal in discover_patterns(
                request.contexts,
                category=request.category,
                instrument=request.instrument,
            )
        )
    )
    relationships = discover_relationships(inputs.series_pairs)
    regimes = discover_regime_signals(tuple(sorted(inputs.regime_windows)))
    anomalies = tuple(
        sorted(
            signal
            for series in inputs.anomaly_series
            for signal in detect_anomalies(series)
        )
    )
    features = tuple(
        sorted(
            signal
            for context in inputs.feature_contexts
            for signal in discover_feature_signals(context)
        )
    )
    concepts, concept_opportunities = _discover_concept_opportunities(
        inputs.documents, generated_at=inputs.generated_at
    )

    opportunities = tuple(
        sorted(
            [
                opportunity_from_pattern(s, generated_at=inputs.generated_at)
                for s in patterns
            ]
            + [
                opportunity_from_relationship(s, generated_at=inputs.generated_at)
                for s in relationships
            ]
            + [
                opportunity_from_regime(s, generated_at=inputs.generated_at)
                for s in regimes
            ]
            + [
                opportunity_from_anomaly(s, generated_at=inputs.generated_at)
                for s in anomalies
            ]
            + [
                opportunity_from_feature(s, generated_at=inputs.generated_at)
                for s in features
            ]
            + list(concept_opportunities)
        )
    )
    ranked = rank_opportunities(opportunities)
    explanations = tuple(explain_opportunity(r) for r in ranked)
    published = publish_research_opportunities(
        ranked, published_at=inputs.published_at or inputs.generated_at
    )
    return ResearchIntelligenceResult(
        patterns=patterns,
        relationships=relationships,
        regimes=regimes,
        anomalies=anomalies,
        features=features,
        concepts=concepts,
        opportunities=opportunities,
        ranked=ranked,
        explanations=explanations,
        published=published,
    )


def summarise(result: ResearchIntelligenceResult) -> str:
    """`docs/76` §13. One human-readable line -- how many opportunities
    were discovered, from how many signals, at what average score."""
    return (
        f"{len(result.opportunities)} opportunity/opportunities from "
        f"{len(result.patterns)} pattern(s), {len(result.relationships)} "
        f"relationship(s), {len(result.regimes)} regime signal(s), "
        f"{len(result.anomalies)} anomaly/anomalies, {len(result.features)} "
        f"feature signal(s) and {len(result.concepts)} concept(s); average "
        f"score {average_score(result.ranked)}."
    )


def average_score(ranked: tuple[RankedOpportunity, ...]) -> Decimal:
    """`docs/76` §13. The mean of every ranked opportunity's own total
    score -- `Decimal("0")` for an empty batch, never a division error."""
    if not ranked:
        return Decimal("0")
    return sum((r.score for r in ranked), Decimal("0")) / Decimal(len(ranked))
