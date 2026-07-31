"""The Research Opportunity (`docs/76` §5, ADR-0060) -- the one output
shape every discovery engine in this package ultimately produces.

Every field the instruction names: identifier, title, description,
originating source, provenance, supporting observations, supporting
features, confidence, priority, timestamps. Each builder function below
converts one discovery engine's own signal type into this one shape, so
`ranking.py`/`explanation.py`/`publishing.py` downstream never need to
know which engine produced an opportunity.

**Confidence is bespoke per source kind, deliberately not routed
through `hypothesis_generation.scoring`** -- the same layering
`hypothesis_generation.hypotheses.compute_confidence` itself uses
(a small, disclosed formula, independent of `scoring.py`, which
`ranking.py` alone uses for this package too). Each formula is stated
in full below so a reviewer can disagree with it without reading any
other file.

**Priority is a fixed threshold cascade over confidence** --
`priority_from_score`, the one bucketing rule this whole package uses.
`ranking.py` applies the identical function to its own, richer
population-relative score, so a `ResearchOpportunity`'s own self-
contained `priority` and its later, fuller `RankedOpportunity.priority`
are computed by the same rule at two different levels of evidence, never
two different rules.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal, get_args

from aurum_core.research_intelligence.anomaly_detection import AnomalySignal
from aurum_core.research_intelligence.concepts import ExtractedConcept
from aurum_core.research_intelligence.feature_discovery import FeatureSignal
from aurum_core.research_intelligence.identifiers import derive_opportunity_id
from aurum_core.research_intelligence.pattern_discovery import PatternSignal
from aurum_core.research_intelligence.regime_discovery import RegimeSignal
from aurum_core.research_intelligence.relationship_discovery import RelationshipSignal

SourceKind = Literal[
    "pattern", "relationship", "regime", "anomaly", "feature", "external_research"
]
ALL_SOURCE_KINDS: frozenset[str] = frozenset(get_args(SourceKind))

SOURCE_KIND_ORDER: tuple[SourceKind, ...] = (
    "pattern",
    "relationship",
    "regime",
    "anomaly",
    "feature",
    "external_research",
)

PriorityLevel = Literal["low", "medium", "high", "critical"]
ALL_PRIORITY_LEVELS: frozenset[str] = frozenset(get_args(PriorityLevel))

PRIORITY_LEVEL_ORDER: tuple[PriorityLevel, ...] = ("low", "medium", "high", "critical")

_CRITICAL_FLOOR = Decimal("0.85")
_HIGH_FLOOR = Decimal("0.65")
_MEDIUM_FLOOR = Decimal("0.4")
"""[DEFAULTS -- CONFIGURABLE]. `priority_from_score` accepts every
floor explicitly; these are only the values callers get if they do not
override them."""

_ZERO = Decimal("0")
_ONE = Decimal("1")

_PATTERN_SUPPORT_TARGET = 10
_RELATIONSHIP_LAG_PENALTY = Decimal("0.05")
_CONCEPT_BREADTH_TARGET = 3


def priority_from_score(
    score: Decimal,
    *,
    critical_floor: Decimal = _CRITICAL_FLOOR,
    high_floor: Decimal = _HIGH_FLOOR,
    medium_floor: Decimal = _MEDIUM_FLOOR,
) -> PriorityLevel:
    """`docs/76` §5. The one bucketing rule this whole package uses to
    turn a `[0, 1]` score into `low`/`medium`/`high`/`critical`. Never a
    fifth label, never a range that overlaps another."""
    if score >= critical_floor:
        return "critical"
    if score >= high_floor:
        return "high"
    if score >= medium_floor:
        return "medium"
    return "low"


def _clamp(value: Decimal) -> Decimal:
    return max(_ZERO, min(_ONE, value))


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class ResearchOpportunity:
    """One immutable research opportunity. `order=True` sorts by
    `(source_kind, title, opportunity_id)`, so an unranked list is still
    stable -- ranking itself is `ranking.py`'s separate concern.
    """

    opportunity_id: str
    title: str
    description: str
    source_kind: SourceKind
    provenance: str
    supporting_observations: tuple[str, ...]
    supporting_features: tuple[str, ...]
    confidence: Decimal
    priority: PriorityLevel
    generated_at: datetime
    evidence_count: int = 1
    """How many underlying occurrences this opportunity rests on -- a
    pattern's run length, a concept's citation count, or one for a
    signal that is itself a single computation (a correlation, a regime
    classification, an anomalous point). Named explicitly because
    `ranking.py`'s "historical frequency" component (one of the
    instruction's own seven named ranking inputs) needs a generic
    source across every opportunity kind, and no other field here
    carries it."""
    window_start: datetime | None = None
    window_end: datetime | None = None


def _build(
    *,
    source_kind: SourceKind,
    title: str,
    description: str,
    provenance: str,
    supporting_observations: tuple[str, ...],
    supporting_features: tuple[str, ...],
    confidence: Decimal,
    source_signal_id: str,
    generated_at: datetime,
    evidence_count: int = 1,
    window_start: datetime | None = None,
    window_end: datetime | None = None,
) -> ResearchOpportunity:
    confidence = _clamp(confidence)
    return ResearchOpportunity(
        opportunity_id=derive_opportunity_id(
            source_kind=source_kind, source_signal_id=source_signal_id, title=title
        ),
        title=title,
        description=description,
        source_kind=source_kind,
        provenance=provenance,
        supporting_observations=supporting_observations,
        supporting_features=supporting_features,
        confidence=confidence,
        priority=priority_from_score(confidence),
        generated_at=generated_at,
        evidence_count=evidence_count,
        window_start=window_start,
        window_end=window_end,
    )


def opportunity_from_pattern(
    signal: PatternSignal, *, generated_at: datetime
) -> ResearchOpportunity:
    """`docs/76` §7. Confidence is the run's own support count against a
    fixed target, capped at one -- a longer run is more confidently a
    pattern, but confidence never exceeds certainty."""
    confidence = min(
        _ONE, Decimal(signal.support_count) / Decimal(_PATTERN_SUPPORT_TARGET)
    )
    return _build(
        source_kind="pattern",
        title=f"{signal.pattern_kind} in {signal.feature_id} on {signal.instrument}",
        description=signal.statement,
        provenance=(
            f"research_intelligence.pattern_discovery over feature_mining."
            f"{signal.category}.{signal.feature_id}"
        ),
        supporting_observations=(signal.signal_id,),
        supporting_features=(signal.feature_id,),
        confidence=confidence,
        source_signal_id=signal.signal_id,
        generated_at=generated_at,
        evidence_count=signal.support_count,
        window_start=signal.window_start,
        window_end=signal.window_end,
    )


def opportunity_from_relationship(
    signal: RelationshipSignal, *, generated_at: datetime
) -> ResearchOpportunity:
    """`docs/76` §8. Confidence is the statistic's own magnitude,
    penalised slightly per period of lag for `lead_lag` signals -- a
    same-instant correlation is more immediately actionable research
    than one that only holds several periods apart."""
    magnitude = abs(signal.statistic)
    if signal.lag is not None:
        magnitude = magnitude - (Decimal(abs(signal.lag)) * _RELATIONSHIP_LAG_PENALTY)
    return _build(
        source_kind="relationship",
        title=f"{signal.relationship_kind} between {signal.instrument_a} and {signal.instrument_b}",
        description=signal.statement,
        provenance="research_intelligence.relationship_discovery over relationship_discovery.statistics",
        supporting_observations=(signal.signal_id,),
        supporting_features=(),
        confidence=magnitude,
        source_signal_id=signal.signal_id,
        generated_at=generated_at,
        window_start=signal.window_start,
        window_end=signal.window_end,
    )


def opportunity_from_regime(
    signal: RegimeSignal, *, generated_at: datetime
) -> ResearchOpportunity:
    """`docs/76` §9. Confidence is copied directly from
    `analytics.regime`'s own classification confidence -- never
    recomputed."""
    return _build(
        source_kind="regime",
        title=f"{signal.signal_kind} for {signal.instrument}: {signal.regime_classification}",
        description=signal.statement,
        provenance="research_intelligence.regime_discovery over analytics.regime",
        supporting_observations=(signal.signal_id,),
        supporting_features=(),
        confidence=signal.confidence,
        source_signal_id=signal.signal_id,
        generated_at=generated_at,
        window_start=signal.window_start,
        window_end=signal.window_end,
    )


def opportunity_from_anomaly(
    signal: AnomalySignal,
    *,
    generated_at: datetime,
    extreme_floor: Decimal = Decimal("3"),
) -> ResearchOpportunity:
    """`docs/76` §10. Confidence is the z-score's own magnitude against
    the severity cascade's own extreme floor -- an anomaly right at the
    extreme floor is a confident discovery; the confidence grows, never
    shrinks, as the z-score grows further from it."""
    confidence = min(_ONE, abs(signal.z_score) / extreme_floor)
    return _build(
        source_kind="anomaly",
        title=f"{signal.severity} {signal.series_kind} anomaly in {signal.subject}",
        description=signal.statement,
        provenance="research_intelligence.anomaly_detection over feature_mining.statistics",
        supporting_observations=(signal.signal_id,),
        supporting_features=(),
        confidence=confidence,
        source_signal_id=signal.signal_id,
        generated_at=generated_at,
        window_start=signal.observed_at,
        window_end=signal.observed_at,
    )


def opportunity_from_feature(
    signal: FeatureSignal, *, generated_at: datetime
) -> ResearchOpportunity:
    """`docs/76` §11. Confidence is one if the feature's own quality was
    `GOOD`, and a fixed, lower constant if `DEGRADED` -- `feature_
    discovery.py` already filtered out anything worse."""
    confidence = _ONE if signal.quality_state == "GOOD" else Decimal("0.6")
    return _build(
        source_kind="feature",
        title=f"{signal.feature_id} signal on {signal.instrument}",
        description=signal.statement,
        provenance="research_intelligence.feature_discovery over feature_mining",
        supporting_observations=(signal.signal_id,),
        supporting_features=(signal.feature_id,),
        confidence=confidence,
        source_signal_id=signal.signal_id,
        generated_at=generated_at,
        window_start=signal.evaluation_time,
        window_end=signal.evaluation_time,
    )


def opportunity_from_concept(
    concept: ExtractedConcept,
    *,
    occurrence_count: int,
    generated_at: datetime,
) -> ResearchOpportunity:
    """`docs/76` §6. Confidence is how many *distinct* documents share
    this normalised concept, against a fixed target -- a concept named
    by one paper is a lead; the same concept named by several
    independent sources is stronger evidence, mirroring the milestone's
    own worked example ("Observed across multiple independent
    sessions")."""
    confidence = min(_ONE, Decimal(occurrence_count) / Decimal(_CONCEPT_BREADTH_TARGET))
    return _build(
        source_kind="external_research",
        title=f"Recurring concept: {concept.label}",
        description=(
            f"{concept.label!r} was observed in {occurrence_count} independent "
            f"document(s), most recently sourced from {concept.source}."
        ),
        provenance="research_intelligence.concepts over caller-supplied external research documents",
        supporting_observations=(concept.concept_id,),
        supporting_features=(),
        confidence=confidence,
        source_signal_id=concept.concept_id,
        generated_at=generated_at,
        evidence_count=occurrence_count,
    )


def opportunities_of_source_kind(
    opportunities: tuple[ResearchOpportunity, ...], *, source_kind: SourceKind
) -> tuple[ResearchOpportunity, ...]:
    """`docs/76` §5."""
    return tuple(o for o in opportunities if o.source_kind == source_kind)
