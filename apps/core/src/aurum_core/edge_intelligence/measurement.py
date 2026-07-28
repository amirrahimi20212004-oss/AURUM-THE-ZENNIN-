"""Edge Measurement (`docs/73` §5, ADR-0057) -- the nine statistics
Milestone 55 names, over one edge's observations.

**Seven of the nine are reused, not reimplemented.** `edge.metrics`
(Milestone 16, ADR-0017) already computes expectancy, win rate, profit
factor, Sharpe and Sortino, and max drawdown with exact `Decimal`
arithmetic, and `edge.reports.compute_edge_stability_score` already
computes stability across chronological folds. Reimplementing them here
would create a second set of formulas that could silently disagree with
the shipped ones -- the failure this platform's "no duplicated business
logic" rule exists to prevent. This module adds exactly the one
statistic the milestone names that no shipped module computes --
**volatility** -- and selects `confidence` from the already-computed
`confidence_score`.

Every function here is a pure reduction over an explicit observation
list. No clock is read (the milestone's Determinism section prohibits
it during calculations), no state is held, and `Decimal` is used
throughout -- never `float` (docs/02 P-03).
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.edge.metrics import EdgeMetrics, generate_edge_metrics
from aurum_core.edge.observations import EdgeObservation
from aurum_core.edge.reports import compute_edge_stability_score
from aurum_core.edge_intelligence.identifiers import derive_measurement_id

_MINIMUM_VOLATILITY_SAMPLE = 2
"""A standard deviation over fewer than two resolved observations is not
a dispersion measure, it is an artefact -- `None` is the honest answer
(the `edge` module's own "never fabricate certainty" discipline)."""


def _resolved_r_multiples(observations: tuple[EdgeObservation, ...]) -> list[Decimal]:
    """Mirrors `edge.metrics._resolved_r_multiples` exactly -- an
    unresolved observation has no realised R-multiple and must never be
    counted as a zero."""
    return [o.r_multiple for o in observations if o.r_multiple is not None]


def compute_volatility(observations: tuple[EdgeObservation, ...]) -> Decimal | None:
    """`docs/73` §5. The population standard deviation of realised
    R-multiples.

    The one statistic Milestone 55 names that no shipped module computes.
    Population rather than sample standard deviation, deliberately: this
    is a descriptive summary of the observations actually recorded, not
    an inference about a wider population the edge was sampled from --
    the identical descriptive-only stance `edge.metrics` takes.

    Uses `Decimal.sqrt()`, so the result is exact to the active decimal
    context and never routed through binary floating point.
    """
    r_multiples = _resolved_r_multiples(observations)
    if len(r_multiples) < _MINIMUM_VOLATILITY_SAMPLE:
        return None
    count = Decimal(len(r_multiples))
    mean = sum(r_multiples, Decimal(0)) / count
    variance = sum(((r - mean) ** 2 for r in r_multiples), Decimal(0)) / count
    return variance.sqrt()


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeMeasurement:
    """`docs/73` §5. The nine named statistics plus the sample counts a
    reader needs to interpret them, and the deterministic id of the
    (edge, window) pair they describe."""

    measurement_id: str
    edge_id: str
    window_start: str
    window_end: str
    sample_count: int
    resolved_count: int
    expectancy: Decimal | None
    win_rate: Decimal | None
    profit_factor: Decimal | None
    sharpe_ratio: Decimal | None
    sortino_ratio: Decimal | None
    max_drawdown: Decimal | None
    volatility: Decimal | None
    stability: Decimal | None
    confidence: Decimal | None
    source_metrics: EdgeMetrics
    """The complete `edge.metrics` result this measurement selected from
    -- kept so every number above can be traced to the shipped
    computation that produced it, rather than only to this summary."""


def measure_edge(
    observations: tuple[EdgeObservation, ...],
    *,
    edge_id: str,
    window_start: str,
    window_end: str,
    fold_count: int = 4,
) -> EdgeMeasurement:
    """`docs/73` §5. `window_start`/`window_end` are caller-supplied
    ISO-8601 strings describing the closed window `observations` covers.

    They are **inputs, never derived from a clock here**: deriving them
    from `datetime.now()` would make the returned `measurement_id`
    change on every call, breaking the reproducibility the milestone's
    Determinism section requires. The caller knows which window it
    selected; this function does not guess.
    """
    ordered = tuple(observations)
    metrics = generate_edge_metrics(list(ordered))
    return EdgeMeasurement(
        measurement_id=derive_measurement_id(
            edge_id=edge_id, window_start=window_start, window_end=window_end
        ),
        edge_id=edge_id,
        window_start=window_start,
        window_end=window_end,
        sample_count=metrics.sample_count,
        resolved_count=metrics.resolved_count,
        expectancy=metrics.expectancy,
        win_rate=metrics.win_rate,
        profit_factor=metrics.profit_factor,
        sharpe_ratio=metrics.sharpe_ratio,
        sortino_ratio=metrics.sortino_ratio,
        max_drawdown=metrics.max_drawdown,
        volatility=compute_volatility(ordered),
        stability=compute_edge_stability_score(list(ordered), fold_count=fold_count),
        confidence=metrics.confidence_score,
        source_metrics=metrics,
    )
