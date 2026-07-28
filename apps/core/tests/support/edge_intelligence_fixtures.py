"""Shared observation/edge/definition constructors for
`edge_intelligence` unit tests.

Every input this module analyses is a frozen dataclass, so the entire
subpackage is testable with **no DB round-trip** -- the reason Milestone
55's tests are overwhelmingly pure. The observation builder mirrors
`tests/test_edge_metrics.py`'s own `_obs` shape exactly (same field set,
same outcome-from-r_multiple derivation) rather than inventing a second
convention, so a test here and a test there describe the same thing.
"""

from datetime import UTC, datetime
from decimal import Decimal

from aurum_core.edge.observations import EdgeObservation
from aurum_core.edge_intelligence.engine import EdgeAnalysisInputs
from aurum_core.edge_intelligence.registry import EdgeDefinition, build_edge_definition
from aurum_core.research.edge_lifecycle.repository import Edge

D = Decimal

NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)
WINDOW_START = "2026-01-01T00:00:00+00:00"
WINDOW_END = "2026-01-31T00:00:00+00:00"

__all__ = [
    "NOW",
    "WINDOW_END",
    "WINDOW_START",
    "D",
    "make_analysis_inputs",
    "make_definition",
    "make_edge",
    "make_observation",
    "make_series",
]


def make_observation(
    *,
    r_multiple: Decimal | None,
    index: int = 0,
    strategy_id: str = "strategy-a",
    setup_type: str = "setup-a",
    session: str = "london",
    direction: str = "long",
    market_regime: str | None = "trending",
    volatility_regime: str | None = "normal",
    trend_state: str | None = "up",
    market_structure_state: str | None = "bullish",
    recorded_at: datetime | None = None,
) -> EdgeObservation:
    """Mirrors `tests/test_edge_metrics.py::_obs` (module docstring)."""
    if r_multiple is None:
        outcome = "unresolved"
    elif r_multiple > 0:
        outcome = "win"
    elif r_multiple < 0:
        outcome = "loss"
    else:
        outcome = "breakeven"
    at = recorded_at if recorded_at is not None else NOW
    return EdgeObservation(
        observation_id=f"obs-{index}",
        source_reference=f"src-{index}",
        recorded_at=at,
        strategy_id=strategy_id,
        setup_type=setup_type,
        direction=direction,  # type: ignore[arg-type]
        session=session,
        entry_time=at,
        day_of_week=1,
        time_of_day_seconds=0,
        outcome=outcome,  # type: ignore[arg-type]
        market_regime=market_regime,
        volatility_regime=volatility_regime,
        trend_state=trend_state,
        market_structure_state=market_structure_state,
        r_multiple=r_multiple,
    )


def make_series(values: list[str], **overrides: object) -> tuple[EdgeObservation, ...]:
    """One observation per R-multiple string, in the order given --
    chronological order is insertion order, matching
    `edge.observations.list_edge_observations`'s own contract."""
    return tuple(
        make_observation(r_multiple=Decimal(v), index=i, **overrides)  # type: ignore[arg-type]
        for i, v in enumerate(values)
    )


def make_edge(
    *,
    edge_id: str = "edge-1",
    edge_type: str = "orb_breakout",
    regime_context: str | None = "trending",
    status: str = "active",
    created_at: datetime | None = None,
) -> Edge:
    """A persisted Milestone 44 `Edge` row, built directly -- no DB."""
    return Edge(
        edge_id=edge_id,
        edge_type=edge_type,
        regime_context=regime_context,
        status=status,  # type: ignore[arg-type]
        created_at=created_at if created_at is not None else NOW,
    )


def make_definition(
    *,
    edge: Edge | None = None,
    originating_hypothesis: str | None = "hyp-1",
    **kwargs: object,
) -> EdgeDefinition:
    return build_edge_definition(
        edge if edge is not None else make_edge(),
        originating_hypothesis=originating_hypothesis,
        **kwargs,  # type: ignore[arg-type]
    )


def make_analysis_inputs(
    *,
    definition: EdgeDefinition | None = None,
    observations: tuple[EdgeObservation, ...] | None = None,
    window_start: str = WINDOW_START,
    window_end: str = WINDOW_END,
    baseline_conditions: tuple[str, ...] = (),
    previous_regime: str | None = None,
    current_regime: str | None = None,
    research_references: tuple[str, ...] = (),
    feature_references: tuple[str, ...] = (),
    fold_count: int = 4,
) -> EdgeAnalysisInputs:
    return EdgeAnalysisInputs(
        definition=definition if definition is not None else make_definition(),
        observations=(
            observations
            if observations is not None
            else make_series(["2", "-1", "2", "-1", "2", "-1", "2", "-1"])
        ),
        window_start=window_start,
        window_end=window_end,
        baseline_conditions=baseline_conditions,
        previous_regime=previous_regime,
        current_regime=current_regime,
        research_references=research_references,
        feature_references=feature_references,
        fold_count=fold_count,
    )
