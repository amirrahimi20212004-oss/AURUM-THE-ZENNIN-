"""`aurum_core.research_intelligence` -- the Research Intelligence
Engine (`docs/76`, ADR-0060). Continuously discovers, ranks, explains
and publishes candidate research opportunities from internal market
observations and external research documents, before Hypothesis
Generation (Milestone 56):

```
market data -> pattern/relationship/regime/anomaly/feature discovery
            -> research opportunities -> ranking -> explanation -> publishing
```

**It only discovers.** It never validates a hypothesis, approves a
hypothesis, executes a trade, allocates capital, mutates portfolio
state, publishes an edge, or makes a trading decision. It writes
nothing and persists nothing -- every test is pure.

Five internal discovery engines, each reusing an already-shipped
platform computation rather than reimplementing one: Pattern Discovery
and Feature Discovery over `feature_mining` (Milestone 21), Relationship
Discovery over `relationship_discovery.statistics` (Milestone 27),
Regime Discovery over `analytics.regime` (Milestone 43). Anomaly
Detection is the one genuinely new engine -- no prior module in this
platform detects anomalies under any name (ADR-0060 Context). External
research is Protocol interfaces only (`providers.py`), never a scraper.

See the module-level docstrings for the full reuse map and design
disclosures; this file only re-exports the public interface.
"""

from aurum_core.research_intelligence.anomaly_detection import (
    ALL_ANOMALY_SEVERITIES,
    ANOMALY_SEVERITY_ORDER,
    AnomalySeverity,
    AnomalySignal,
    anomalies_of_severity,
    classify_severity,
    detect_anomalies,
)
from aurum_core.research_intelligence.concepts import (
    ExtractedConcept,
    concepts_for_label,
    extract_concepts,
    normalise_concept_label,
)
from aurum_core.research_intelligence.engine import (
    PatternDiscoveryRequest,
    ResearchIntelligenceInputs,
    ResearchIntelligenceResult,
    average_score,
    discover_research,
    summarise,
)
from aurum_core.research_intelligence.explanation import (
    ALL_CONFIDENCE_LABELS,
    ConfidenceLabel,
    ResearchExplanation,
    confidence_label,
    explain_opportunity,
    render_explanation_lines,
)
from aurum_core.research_intelligence.feature_discovery import (
    FeatureSignal,
    discover_feature_signals,
    feature_signals_for_category,
)
from aurum_core.research_intelligence.identifiers import (
    derive_anomaly_signal_id,
    derive_concept_id,
    derive_document_id,
    derive_feature_signal_id,
    derive_opportunity_id,
    derive_pattern_signal_id,
    derive_publication_id,
    derive_regime_signal_id,
    derive_relationship_signal_id,
)
from aurum_core.research_intelligence.lifecycle import (
    ALL_RESEARCH_INTELLIGENCE_STAGES,
    RESEARCH_INTELLIGENCE_STAGE_ORDER,
    ResearchIntelligenceStage,
    stage_index,
)
from aurum_core.research_intelligence.market_inputs import (
    AnomalySeries,
    ExternalResearchDocument,
    FeatureComputationContext,
    InstrumentSeriesPair,
    InvalidMarketInputError,
    MarketBar,
    RegimeWindow,
    validate_anomaly_series,
    validate_document,
    validate_regime_window,
    validate_series_pair,
)
from aurum_core.research_intelligence.opportunities import (
    ALL_PRIORITY_LEVELS,
    ALL_SOURCE_KINDS,
    PRIORITY_LEVEL_ORDER,
    SOURCE_KIND_ORDER,
    PriorityLevel,
    ResearchOpportunity,
    SourceKind,
    opportunities_of_source_kind,
    opportunity_from_anomaly,
    opportunity_from_concept,
    opportunity_from_feature,
    opportunity_from_pattern,
    opportunity_from_regime,
    opportunity_from_relationship,
    priority_from_score,
)
from aurum_core.research_intelligence.pattern_discovery import (
    ALL_PATTERN_KINDS,
    MIN_SUPPORT,
    PATTERN_KIND_ORDER,
    Direction,
    PatternKind,
    PatternSignal,
    discover_patterns,
    patterns_of_kind,
)
from aurum_core.research_intelligence.providers import (
    KNOWN_PROVIDER_SOURCES,
    ProviderSource,
    ResearchProvider,
)
from aurum_core.research_intelligence.publishing import (
    PublishedResearchOpportunity,
    publish_research_opportunities,
    publish_research_opportunity,
    to_market_observation,
)
from aurum_core.research_intelligence.ranking import (
    RankedOpportunity,
    rank_opportunities,
    score_opportunity,
    top_opportunities,
)
from aurum_core.research_intelligence.regime_discovery import (
    ALL_REGIME_SIGNAL_KINDS,
    REGIME_SIGNAL_KIND_ORDER,
    RegimeSignal,
    RegimeSignalKind,
    classify_window,
    discover_regime_signals,
    regime_signals_of_kind,
)
from aurum_core.research_intelligence.relationship_discovery import (
    ALL_RELATIONSHIP_SIGNAL_KINDS,
    RELATIONSHIP_SIGNAL_KIND_ORDER,
    RelationshipSignal,
    RelationshipSignalKind,
    discover_relationships,
    find_correlation,
    find_correlation_shift,
    find_lead_lag,
    relationships_of_kind,
)

__all__ = [
    "ALL_ANOMALY_SEVERITIES",
    "ALL_CONFIDENCE_LABELS",
    "ALL_PATTERN_KINDS",
    "ALL_PRIORITY_LEVELS",
    "ALL_REGIME_SIGNAL_KINDS",
    "ALL_RELATIONSHIP_SIGNAL_KINDS",
    "ALL_RESEARCH_INTELLIGENCE_STAGES",
    "ALL_SOURCE_KINDS",
    "ANOMALY_SEVERITY_ORDER",
    "KNOWN_PROVIDER_SOURCES",
    "MIN_SUPPORT",
    "PATTERN_KIND_ORDER",
    "PRIORITY_LEVEL_ORDER",
    "REGIME_SIGNAL_KIND_ORDER",
    "RELATIONSHIP_SIGNAL_KIND_ORDER",
    "RESEARCH_INTELLIGENCE_STAGE_ORDER",
    "SOURCE_KIND_ORDER",
    "AnomalySeries",
    "AnomalySeverity",
    "AnomalySignal",
    "ConfidenceLabel",
    "Direction",
    "ExternalResearchDocument",
    "ExtractedConcept",
    "FeatureComputationContext",
    "FeatureSignal",
    "InstrumentSeriesPair",
    "InvalidMarketInputError",
    "MarketBar",
    "PatternDiscoveryRequest",
    "PatternKind",
    "PatternSignal",
    "PriorityLevel",
    "ProviderSource",
    "PublishedResearchOpportunity",
    "RankedOpportunity",
    "RegimeSignal",
    "RegimeSignalKind",
    "RegimeWindow",
    "RelationshipSignal",
    "RelationshipSignalKind",
    "ResearchExplanation",
    "ResearchIntelligenceInputs",
    "ResearchIntelligenceResult",
    "ResearchIntelligenceStage",
    "ResearchOpportunity",
    "ResearchProvider",
    "SourceKind",
    "anomalies_of_severity",
    "average_score",
    "classify_severity",
    "classify_window",
    "concepts_for_label",
    "confidence_label",
    "derive_anomaly_signal_id",
    "derive_concept_id",
    "derive_document_id",
    "derive_feature_signal_id",
    "derive_opportunity_id",
    "derive_pattern_signal_id",
    "derive_publication_id",
    "derive_regime_signal_id",
    "derive_relationship_signal_id",
    "detect_anomalies",
    "discover_feature_signals",
    "discover_patterns",
    "discover_regime_signals",
    "discover_relationships",
    "discover_research",
    "explain_opportunity",
    "extract_concepts",
    "feature_signals_for_category",
    "find_correlation",
    "find_correlation_shift",
    "find_lead_lag",
    "normalise_concept_label",
    "opportunities_of_source_kind",
    "opportunity_from_anomaly",
    "opportunity_from_concept",
    "opportunity_from_feature",
    "opportunity_from_pattern",
    "opportunity_from_regime",
    "opportunity_from_relationship",
    "patterns_of_kind",
    "priority_from_score",
    "publish_research_opportunities",
    "publish_research_opportunity",
    "rank_opportunities",
    "regime_signals_of_kind",
    "relationships_of_kind",
    "render_explanation_lines",
    "score_opportunity",
    "stage_index",
    "summarise",
    "to_market_observation",
    "top_opportunities",
    "validate_anomaly_series",
    "validate_document",
    "validate_regime_window",
    "validate_series_pair",
]
