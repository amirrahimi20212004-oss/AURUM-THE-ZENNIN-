"""The Edge Intelligence aggregate (`docs/73` §12, ADR-0057) -- one
deterministic pass over one edge, producing all seven components.

`analyse_edge` is **pure**: every input is supplied by the caller, no
clock is read, no database is touched, and nothing is written. That is
what makes the milestone's Success Criteria checkable in a single
assertion -- calling it twice with the same inputs returns two equal
results, including every derived identifier.

The DB-touching wrapper is `gather_edge_analysis_inputs`, which reads
the persisted Milestone 44 edge and the Milestone 16 observations and
then calls straight through. It adds no analysis of its own, mirroring
`operator.daily_briefing.generation`'s own precedent (ADR-0056).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.edge.observations import EdgeObservation
from aurum_core.edge_intelligence.attribution import EdgeAttribution, attribute_edge
from aurum_core.edge_intelligence.decay import DecayReport, detect_decay
from aurum_core.edge_intelligence.explanation import EdgeExplanation, explain_edge
from aurum_core.edge_intelligence.graph import EdgeKnowledgeGraph, build_edge_graph
from aurum_core.edge_intelligence.health import EdgeHealthAssessment, assess_edge_health
from aurum_core.edge_intelligence.measurement import EdgeMeasurement, measure_edge
from aurum_core.edge_intelligence.recommendations import (
    ALL_LIFECYCLE_ACTIONS,
    LifecycleRecommendation,
    recommend_lifecycle_action,
)
from aurum_core.edge_intelligence.registry import EdgeDefinition


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeAnalysisInputs:
    """Everything one analysis reads. Bundled so the pure entry point
    and every test construct the identical shape."""

    definition: EdgeDefinition
    observations: tuple[EdgeObservation, ...]
    window_start: str
    window_end: str
    baseline_conditions: tuple[str, ...] = ()
    previous_regime: str | None = None
    current_regime: str | None = None
    research_references: tuple[str, ...] = ()
    feature_references: tuple[str, ...] = ()
    fold_count: int = 4


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeAnalysis:
    """`docs/73` §12. All seven components for one edge."""

    definition: EdgeDefinition
    measurement: EdgeMeasurement
    attribution: EdgeAttribution
    decay: DecayReport
    assessment: EdgeHealthAssessment
    recommendation: LifecycleRecommendation
    graph: EdgeKnowledgeGraph
    explanation: EdgeExplanation


def analyse_edge(inputs: EdgeAnalysisInputs) -> EdgeAnalysis:
    """`docs/73` §12. Pure -- no clock, no database, no writes (module
    docstring)."""
    definition = inputs.definition
    edge_id = definition.edge_id

    measurement = measure_edge(
        inputs.observations,
        edge_id=edge_id,
        window_start=inputs.window_start,
        window_end=inputs.window_end,
        fold_count=inputs.fold_count,
    )
    attribution = attribute_edge(inputs.observations, edge_id=edge_id)
    decay = detect_decay(
        inputs.observations,
        edge_id=edge_id,
        current_confidence=measurement.confidence,
        baseline_conditions=inputs.baseline_conditions,
        previous_regime=inputs.previous_regime,
        current_regime=inputs.current_regime,
        fold_count=inputs.fold_count,
    )
    assessment = assess_edge_health(measurement=measurement, decay=decay)
    recommendation = recommend_lifecycle_action(
        assessment=assessment, current_status=definition.status
    )
    graph = build_edge_graph(
        edge_id=edge_id,
        hypothesis_reference=definition.originating_hypothesis,
        research_references=inputs.research_references,
        feature_references=inputs.feature_references,
        regime_references=attribution.applicable_regimes,
        asset_references=attribution.applicable_assets,
        strategy_references=attribution.applicable_assets,
    )
    explanation = explain_edge(
        status=definition.status,
        measurement=measurement,
        attribution=attribution,
        decay=decay,
        assessment=assessment,
        recommendation=recommendation,
    )
    return EdgeAnalysis(
        definition=definition,
        measurement=measurement,
        attribution=attribution,
        decay=decay,
        assessment=assessment,
        recommendation=recommendation,
        graph=graph,
        explanation=explanation,
    )


def analyse_edges(
    inputs: tuple[EdgeAnalysisInputs, ...],
) -> tuple[EdgeAnalysis, ...]:
    """`docs/73` §12. Sorted by `edge_id` so a batch result is stable
    regardless of input order (the milestone's mandatory stable
    ordering)."""
    return tuple(
        sorted(
            (analyse_edge(i) for i in inputs),
            key=lambda analysis: analysis.definition.edge_id,
        )
    )


def summarise_recommendations(
    analyses: tuple[EdgeAnalysis, ...],
) -> dict[str, int]:
    """`docs/73` §12. Count per action, in `ALL_LIFECYCLE_ACTIONS`
    order. A plain `dict` preserves insertion order in Python 3.7+, so
    this is deterministic."""
    return {
        action: sum(1 for a in analyses if a.recommendation.action == action)
        for action in sorted(ALL_LIFECYCLE_ACTIONS)
    }


def gather_edge_analysis_inputs(
    definition: EdgeDefinition,
    *,
    observations: tuple[EdgeObservation, ...],
    window_start: datetime,
    window_end: datetime,
    baseline_conditions: tuple[str, ...] = (),
    previous_regime: str | None = None,
    research_references: tuple[str, ...] = (),
    feature_references: tuple[str, ...] = (),
    fold_count: int = 4,
) -> EdgeAnalysisInputs:
    """`docs/73` §12. Converts a caller's window datetimes into the
    ISO-8601 strings the deterministic identifiers hash over.

    The window is an **input**, never `datetime.now()`: see
    `measurement.measure_edge`'s own docstring for why deriving it here
    would break reproducibility.
    """
    return EdgeAnalysisInputs(
        definition=definition,
        observations=observations,
        window_start=window_start.isoformat(),
        window_end=window_end.isoformat(),
        baseline_conditions=baseline_conditions,
        previous_regime=previous_regime,
        current_regime=definition.regime_context,
        research_references=research_references,
        feature_references=feature_references,
        fold_count=fold_count,
    )


def total_resolved_observations(analyses: tuple[EdgeAnalysis, ...]) -> int:
    """`docs/73` §12."""
    return sum(a.measurement.resolved_count for a in analyses)


def average_confidence(analyses: tuple[EdgeAnalysis, ...]) -> Decimal | None:
    """`docs/73` §12. `None` for an empty batch -- never a fabricated
    zero."""
    if not analyses:
        return None
    total = sum((a.assessment.confidence for a in analyses), Decimal(0))
    return total / Decimal(len(analyses))
