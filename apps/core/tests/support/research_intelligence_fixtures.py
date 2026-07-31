"""Shared constructors for `research_intelligence` unit tests.

Every input this package consumes is caller-supplied -- market bars,
instrument series pairs, regime windows, anomaly series, external
research documents -- so the whole test suite runs without a database,
mirroring `hypothesis_generation`/`validation_intelligence`'s own "all
tests remain pure" precedent.

`bars_up_to`/`point_in_time_contexts` exist specifically to avoid a real
trap: `feature_mining` enforces "no bar timestamp may exceed
`evaluation_time`" (`LookAheadViolationError`), so a naive fixture
sharing one full bar series across contexts with earlier evaluation
times silently produces zero features -- discovered directly while
smoke-testing this milestone, not a hypothetical.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.feature_mining import FeatureComputationContext, MarketBar
from aurum_core.research_intelligence.anomaly_detection import AnomalySignal
from aurum_core.research_intelligence.identifiers import (
    derive_anomaly_signal_id,
    derive_pattern_signal_id,
    derive_regime_signal_id,
    derive_relationship_signal_id,
)
from aurum_core.research_intelligence.market_inputs import (
    AnomalySeries,
    ExternalResearchDocument,
    InstrumentSeriesPair,
    RegimeWindow,
)
from aurum_core.research_intelligence.opportunities import ResearchOpportunity
from aurum_core.research_intelligence.pattern_discovery import PatternSignal
from aurum_core.research_intelligence.regime_discovery import RegimeSignal
from aurum_core.research_intelligence.relationship_discovery import RelationshipSignal

D = Decimal
NOW = datetime(2026, 1, 1, tzinfo=UTC)

_DEFAULT_LOW_DELTA = D("0.5")
_DEFAULT_HIGH_DELTA = D("4")
_DEFAULT_RELATIONSHIP_STATISTIC = D("0.8")
_DEFAULT_REGIME_CONFIDENCE = D("0.7")
_DEFAULT_ANOMALY_VALUE = D("1000")
_DEFAULT_ANOMALY_Z_SCORE = D("3.5")
_DEFAULT_OPPORTUNITY_CONFIDENCE = D("0.6")

__all__ = [
    "NOW",
    "D",
    "flat_bars",
    "make_anomaly_series",
    "make_anomaly_signal",
    "make_document",
    "make_opportunity",
    "make_pattern_signal",
    "make_regime_signal",
    "make_regime_window",
    "make_relationship_signal",
    "make_series_pair",
    "point_in_time_contexts",
    "ramp_bars",
    "regime_shift_contexts",
]


def flat_bars(
    n: int, *, price: Decimal = Decimal("100"), start: datetime = NOW
) -> tuple[MarketBar, ...]:
    """`n` bars at a constant price -- zero variance, useful for
    exercising "no signal, no variance" paths."""
    return tuple(
        MarketBar(
            timestamp=start + timedelta(minutes=i),
            open=price,
            high=price + D("1"),
            low=price - D("1"),
            close=price,
            volume=D("1000"),
        )
        for i in range(n)
    )


def ramp_bars(
    n: int,
    *,
    deltas: tuple[Decimal, ...] | None = None,
    start_price: Decimal = Decimal("100"),
    start: datetime = NOW,
) -> tuple[MarketBar, ...]:
    """`n` bars, each moving by the next value in `deltas` (cycled) --
    deterministic, varied data so features have real variance to
    classify. Defaults to a fixed six-value cycle rather than randomness
    (this package's own Determinism section)."""
    cycle = deltas or (D("2"), D("-1"), D("3"), D("-2"), D("1"), D("-1.5"))
    bars = []
    price = start_price
    for i in range(n):
        price = price + cycle[i % len(cycle)]
        bars.append(
            MarketBar(
                timestamp=start + timedelta(minutes=i),
                open=price,
                high=price + D("1"),
                low=price - D("1"),
                close=price,
                volume=D("1000") + Decimal(i % 5) * D("50"),
            )
        )
    return tuple(bars)


def regime_shift_contexts(
    *,
    instrument: str = "EURUSD",
    timeframe: str = "5m",
    warmup: int = 25,
    count: int = 30,
    low_delta: Decimal = _DEFAULT_LOW_DELTA,
    high_delta: Decimal = _DEFAULT_HIGH_DELTA,
) -> tuple[FeatureComputationContext, ...]:
    """A sustained low-momentum phase followed by a sustained high-
    momentum phase -- unlike `ramp_bars`' oscillating cycle, this stays
    on one side of its own mean for several consecutive evaluations,
    the shape needed to exercise `pattern_discovery`'s run/reversal
    detection (an oscillating series produces isolated spikes, never a
    run -- confirmed directly while building this fixture)."""
    total = warmup + count
    deltas = tuple(low_delta for _ in range(total // 2)) + tuple(
        high_delta for _ in range(total - total // 2)
    )
    all_bars = ramp_bars(total, deltas=deltas)
    return tuple(
        FeatureComputationContext(
            bars=tuple(all_bars[: warmup + i + 1]),
            instrument=instrument,
            timeframe=timeframe,
            evaluation_time=all_bars[warmup + i].timestamp,
        )
        for i in range(count)
    )


def point_in_time_contexts(
    *,
    instrument: str = "EURUSD",
    timeframe: str = "5m",
    total_bars: int = 60,
    warmup: int = 25,
    count: int = 20,
    deltas: tuple[Decimal, ...] | None = None,
) -> tuple[FeatureComputationContext, ...]:
    """`count` contexts, each seeing only the bars up to its own
    `evaluation_time` -- the realistic, look-ahead-safe shape every
    `feature_mining` computation requires. Mirrors the exact fixture
    that first exposed the look-ahead trap this module's docstring
    describes."""
    all_bars = ramp_bars(total_bars, deltas=deltas)
    return tuple(
        FeatureComputationContext(
            bars=tuple(all_bars[: warmup + i + 1]),
            instrument=instrument,
            timeframe=timeframe,
            evaluation_time=all_bars[warmup + i].timestamp,
        )
        for i in range(count)
    )


def make_series_pair(
    *,
    instrument_a: str = "EURUSD",
    instrument_b: str = "GBPUSD",
    series_a: tuple[Decimal, ...] | None = None,
    series_b: tuple[Decimal, ...] | None = None,
    window_start: datetime = NOW,
    window_end: datetime = NOW + timedelta(hours=1),
) -> InstrumentSeriesPair:
    resolved_a = series_a if series_a is not None else tuple(D(i) for i in range(1, 21))
    resolved_b = (
        series_b if series_b is not None else tuple(D(i) * D("2") for i in range(1, 21))
    )
    return InstrumentSeriesPair(
        instrument_a=instrument_a,
        instrument_b=instrument_b,
        series_a=resolved_a,
        series_b=resolved_b,
        window_start=window_start,
        window_end=window_end,
    )


def make_regime_window(
    *,
    instrument: str = "EURUSD",
    series: tuple[Decimal, ...] | None = None,
    window_start: datetime = NOW,
    window_end: datetime = NOW + timedelta(hours=1),
) -> RegimeWindow:
    resolved = (
        series
        if series is not None
        else tuple(D(100) + D(i) * D("3") for i in range(15))
    )
    return RegimeWindow(
        instrument=instrument,
        series=resolved,
        window_start=window_start,
        window_end=window_end,
    )


def make_anomaly_series(
    *,
    subject: str = "EURUSD",
    series_kind: str = "volume",
    values: tuple[Decimal, ...] | None = None,
    timestamps: tuple[datetime, ...] | None = None,
) -> AnomalySeries:
    resolved_values = values if values is not None else (D("100"),) * 10 + (D("1000"),)
    resolved_timestamps = (
        timestamps
        if timestamps is not None
        else tuple(NOW + timedelta(minutes=i) for i in range(len(resolved_values)))
    )
    return AnomalySeries(
        subject=subject,
        series_kind=series_kind,
        values=resolved_values,
        timestamps=resolved_timestamps,
    )


def make_document(
    *,
    source: str = "arxiv",
    title: str = "Gamma Exposure Effects",
    abstract: str = "An analysis of gamma exposure effects on intraday price action.",
    raw_concepts: tuple[str, ...] = ("Gamma Exposure", "VWAP"),
    published_at: datetime = NOW,
    retrieved_at: datetime = NOW + timedelta(days=1),
    citation: str = "",
) -> ExternalResearchDocument:
    return ExternalResearchDocument(
        source=source,
        title=title,
        abstract=abstract,
        raw_concepts=raw_concepts,
        published_at=published_at,
        retrieved_at=retrieved_at,
        citation=citation,
    )


def make_pattern_signal(
    *,
    pattern_kind: str = "momentum_cluster",
    category: str = "momentum",
    feature_id: str = "FM-MOM-001",
    instrument: str = "EURUSD",
    direction: str = "high",
    support_count: int = 4,
    window_start: datetime = NOW,
    window_end: datetime = NOW + timedelta(minutes=3),
) -> PatternSignal:
    return PatternSignal(
        pattern_kind=pattern_kind,  # type: ignore[arg-type]
        category=category,  # type: ignore[arg-type]
        feature_id=feature_id,
        instrument=instrument,
        direction=direction,  # type: ignore[arg-type]
        support_count=support_count,
        window_start=window_start,
        window_end=window_end,
        signal_id=derive_pattern_signal_id(
            pattern_kind=pattern_kind,
            category=category,
            instrument=instrument,
            window_start=window_start.isoformat(),
            window_end=window_end.isoformat(),
        ),
        statement=f"{feature_id} was observed {direction} for {support_count} evaluation(s) on {instrument}.",
    )


def make_relationship_signal(
    *,
    relationship_kind: str = "correlation",
    instrument_a: str = "EURUSD",
    instrument_b: str = "GBPUSD",
    statistic: Decimal = _DEFAULT_RELATIONSHIP_STATISTIC,
    lag: int | None = None,
    window_start: datetime = NOW,
    window_end: datetime = NOW + timedelta(hours=1),
) -> RelationshipSignal:
    return RelationshipSignal(
        relationship_kind=relationship_kind,  # type: ignore[arg-type]
        instrument_a=instrument_a,
        instrument_b=instrument_b,
        statistic=statistic,
        lag=lag,
        window_start=window_start,
        window_end=window_end,
        signal_id=derive_relationship_signal_id(
            relationship_kind=relationship_kind,
            instrument_a=instrument_a,
            instrument_b=instrument_b,
            window_start=window_start.isoformat(),
            window_end=window_end.isoformat(),
        ),
        statement=f"{instrument_a} and {instrument_b} were observed with a correlation of {statistic}.",
    )


def make_regime_signal(
    *,
    signal_kind: str = "regime_state",
    instrument: str = "EURUSD",
    regime_classification: str = "trending",
    previous_classification: str | None = None,
    confidence: Decimal = _DEFAULT_REGIME_CONFIDENCE,
    window_start: datetime = NOW,
    window_end: datetime = NOW + timedelta(hours=1),
) -> RegimeSignal:
    return RegimeSignal(
        signal_kind=signal_kind,  # type: ignore[arg-type]
        instrument=instrument,
        regime_classification=regime_classification,  # type: ignore[arg-type]
        previous_classification=previous_classification,  # type: ignore[arg-type]
        confidence=confidence,
        window_start=window_start,
        window_end=window_end,
        signal_id=derive_regime_signal_id(
            instrument=instrument,
            regime_classification=regime_classification,
            window_start=window_start.isoformat(),
            window_end=window_end.isoformat(),
        ),
        statement=f"{instrument} was observed in a {regime_classification} regime with confidence {confidence}.",
    )


def make_anomaly_signal(
    *,
    subject: str = "EURUSD",
    series_kind: str = "volume",
    severity: str = "extreme",
    value: Decimal = _DEFAULT_ANOMALY_VALUE,
    z_score: Decimal = _DEFAULT_ANOMALY_Z_SCORE,
    observed_at: datetime = NOW,
) -> AnomalySignal:
    return AnomalySignal(
        subject=subject,
        series_kind=series_kind,
        severity=severity,  # type: ignore[arg-type]
        value=value,
        z_score=z_score,
        observed_at=observed_at,
        signal_id=derive_anomaly_signal_id(
            subject=subject,
            series_kind=series_kind,
            observed_at=observed_at.isoformat(),
            severity=severity,
        ),
        statement=f"{subject} was observed with a {severity} {series_kind} anomaly (z-score {z_score}) at {observed_at.isoformat()}.",
    )


def make_opportunity(
    *,
    opportunity_id: str = "rop-0000000000000000000000000000000",
    title: str = "Test opportunity",
    description: str = "A test opportunity.",
    source_kind: str = "pattern",
    provenance: str = "test",
    supporting_observations: tuple[str, ...] = ("sig-1",),
    supporting_features: tuple[str, ...] = (),
    confidence: Decimal = _DEFAULT_OPPORTUNITY_CONFIDENCE,
    priority: str = "medium",
    generated_at: datetime = NOW,
    evidence_count: int = 1,
    window_start: datetime | None = None,
    window_end: datetime | None = None,
) -> ResearchOpportunity:
    return ResearchOpportunity(
        opportunity_id=opportunity_id,
        title=title,
        description=description,
        source_kind=source_kind,  # type: ignore[arg-type]
        provenance=provenance,
        supporting_observations=supporting_observations,
        supporting_features=supporting_features,
        confidence=confidence,
        priority=priority,  # type: ignore[arg-type]
        generated_at=generated_at,
        evidence_count=evidence_count,
        window_start=window_start,
        window_end=window_end,
    )
