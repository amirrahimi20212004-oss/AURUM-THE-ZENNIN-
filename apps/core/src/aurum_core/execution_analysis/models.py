"""Value types for the Execution Attribution and Realised Edge
Decomposition engine (Milestone 19, ADR-0020, `docs/33`). Every
dataclass here is a pure, immutable value — no behaviour, no I/O, no
database (this module owns no schema, mirroring `probability`'s own
schema-less precedent — see the package `__init__.py` docstring and
ADR-0020 for the rationale).

**`TradeExecutionRecord` is the one input shape this whole module
consumes.** It is never autonomously assembled from `research`/`paper`
— exactly the "explicit input, never autonomously fetched" discipline
`edge.observations` already established for its own caller-supplied
fields (P-11). Two genuine platform facts make this the only honest
design: (1) the `CostModel`/`CostAssumptions` values (spread, slippage,
commission) an experiment or paper session actually used are **not
persisted anywhere queryable** in this platform — `research.experiments.
ExperimentRecord.execution_model_version` records only a version
*string* (e.g. `"doc-11-v1"`), never the concrete `DecimalValue`s a
`CostModel` instance held at runtime; (2) no confirmed overnight-
financing/swap rate exists for any broker this platform has evaluated
(`paper.ledger.record_swap_charge`'s own docstring: "no confirmed
overnight-rollover rate exists for any broker Aurum has evaluated").
A caller who ran the backtest or paper session, and therefore actually
knows these figures, supplies them explicitly; this module never goes
looking for them.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

from aurum_core.common.time import require_utc
from aurum_core.edge import EvidenceStatus

Direction = Literal["long", "short"]

_VALID_DIRECTIONS: frozenset[str] = frozenset({"long", "short"})


@dataclass(frozen=True, slots=True, kw_only=True)
class TradeExecutionRecord:
    """One completed trade's execution facts, exactly as a caller
    already knows them — never fabricated, never re-derived from a
    price series this module does not have access to.

    Only `trade_reference`, `strategy_id`, `direction`, `entry_time`,
    `actual_entry`, and `net_r` are mandatory — the one price
    (`actual_entry`) and the one outcome (`net_r`) every completed
    trade, from any source, always has. Everything else is optional and
    individually gradeable (`execution_analysis.validation`) — a
    missing `commission_cost_r` or `financing_cost_r` is treated as an
    honestly-unknown zero contribution (see `execution_costs.
    compute_execution_attribution`'s own docstring), never silently
    dropped from the record.
    """

    trade_reference: str
    """Opaque, caller-supplied pointer back to whatever produced this
    trade (a `research` correlation ID, a `paper` position ID, an
    `edge` `source_reference` — this module does not care which)."""
    strategy_id: str
    direction: Direction
    entry_time: datetime
    exit_time: datetime | None
    net_r: Decimal
    """The ground-truth realised R-multiple — reused verbatim from
    whatever already computed it (`research.execution.TradeResult.
    r_multiple`, `paper.positions.PaperClosedPosition.r_multiple`,
    `edge.observations.EdgeObservation.r_multiple`), never recomputed a
    second, potentially-diverging way."""

    risk_per_unit: Decimal | None = None
    """`abs(candidate.entry_price - candidate.stop_price)` in price
    units — needed to convert `expected_entry`/`expected_exit` price
    gaps into R-multiples (`execution_costs.compute_execution_
    attribution`'s `expected_edge_r`). `None` when unknown; every field
    depending on it degrades to `None` rather than guessing a
    denominator."""
    expected_entry: Decimal | None = None
    """The strategy's own originally-planned entry level (e.g. a
    `SetupCandidate.entry_price`) — distinct from `actual_entry`, which
    is what was actually filled."""
    actual_entry: Decimal
    expected_exit: Decimal | None = None
    """Whichever of the planned stop/target level actually triggered,
    *before* any cost adjustment — the level `resolve_open_position`
    (`research.execution`) identified, not the cost-adjusted
    `actual_exit`."""
    actual_exit: Decimal | None = None

    spread_cost_r: Decimal | None = None
    slippage_cost_r: Decimal | None = None
    commission_cost_r: Decimal | None = None
    financing_cost_r: Decimal | None = None

    requested_size: Decimal | None = None
    filled_size: Decimal | None = None
    """Partial fills are **not modelled anywhere in this platform**
    (`docs/11` §6: "Not modelled... every order is simulated as filling
    completely... or not at all"). These two fields exist purely so a
    caller who happens to be describing a venue that *does* support
    partial fills (a future extension, not this platform's own
    execution model) has somewhere honest to record the discrepancy;
    no cost computation in this module currently depends on them."""

    market_regime: str | None = None
    session: str | None = None
    expected_probability: Decimal | None = None
    instrument: str | None = None
    """This platform is single-instrument (XAU/USD) in v1 (`docs/01`
    §3.1) — `None` when a caller does not supply one, grouped under
    `"unknown"` by `execution_analysis.filters`, never fabricated as a
    hardcoded constant."""

    def __post_init__(self) -> None:
        if not self.trade_reference.strip():
            raise ValueError("trade_reference must be a non-empty string")
        if not self.strategy_id.strip():
            raise ValueError("strategy_id must be a non-empty string")
        if self.direction not in _VALID_DIRECTIONS:
            raise ValueError(
                f"direction must be one of {sorted(_VALID_DIRECTIONS)}, "
                f"got {self.direction!r}"
            )
        require_utc(self.entry_time, field_name="entry_time")
        if self.exit_time is not None:
            require_utc(self.exit_time, field_name="exit_time")
            if self.exit_time < self.entry_time:
                raise ValueError("exit_time must not precede entry_time")
        if self.risk_per_unit is not None and self.risk_per_unit <= 0:
            raise ValueError("risk_per_unit must be > 0")
        if (
            self.requested_size is not None
            and self.filled_size is not None
            and self.filled_size > self.requested_size
        ):
            raise ValueError("filled_size must not exceed requested_size")
        if self.expected_probability is not None and not (
            Decimal(0) <= self.expected_probability <= Decimal(1)
        ):
            raise ValueError(
                f"expected_probability must be within [0, 1], got "
                f"{self.expected_probability}"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class ExecutionAttribution:
    """`execution_costs.compute_execution_attribution`'s one output
    shape — every field the task brief's own list names."""

    trade_reference: str
    expected_entry: Decimal | None
    actual_entry: Decimal
    expected_exit: Decimal | None
    actual_exit: Decimal | None
    expected_edge_r: Decimal | None
    gross_r: Decimal
    net_r: Decimal
    spread_cost_r: Decimal | None
    slippage_cost_r: Decimal | None
    commission_cost_r: Decimal | None
    financing_cost_r: Decimal | None
    total_execution_cost_r: Decimal | None
    execution_efficiency_pct: Decimal | None
    edge_retained_pct: Decimal | None


@dataclass(frozen=True, slots=True, kw_only=True)
class AttributionWaterfall:
    """`attribution.decompose_trade`'s one output shape — the task
    brief's own six-step waterfall, Expected Edge down to Net Realised
    Edge, with `timing_r` as the disclosed residual that makes the
    waterfall telescope exactly (see `attribution`'s own module
    docstring)."""

    trade_reference: str
    expected_edge_r: Decimal | None
    spread_r: Decimal
    slippage_r: Decimal
    commission_r: Decimal
    financing_r: Decimal
    timing_r: Decimal | None
    net_realised_edge_r: Decimal

    @property
    def is_fully_explained(self) -> bool:
        """`True` when `expected_edge_r` (and therefore `timing_r`) is
        known — every step of the waterfall is populated, nothing is
        silently missing. `False` only ever means "no expected-price
        anchor was supplied," never "a step was dropped.\" """
        return self.timing_r is not None


@dataclass(frozen=True, slots=True, kw_only=True)
class ExecutionQualityStats:
    """`quality.compute_execution_quality_stats`'s one output shape.

    Three fields exist specifically to power `reports.py`'s ranking
    questions, each a distinct lens (never conflated into one generic
    "quality" number): `average_total_execution_cost_r` ("highest/
    lowest cost strategies" — magnitude of cost), `average_edge_
    retained_pct` ("best/worst edge retention" — how much of the edge
    survived costs), `execution_stability` ("highest/lowest execution
    quality" — how *consistent* costs are trade-to-trade, independent
    of their magnitude).
    """

    sample_count: int
    resolved_count: int
    average_slippage_r: Decimal | None
    median_slippage_r: Decimal | None
    worst_slippage_r: Decimal | None
    best_slippage_r: Decimal | None
    average_spread_r: Decimal | None
    median_spread_r: Decimal | None
    average_commission_r: Decimal | None
    average_total_execution_cost_r: Decimal | None
    average_edge_retained_pct: Decimal | None
    cost_distribution: dict[str, int]
    fill_consistency: Decimal | None
    execution_stability: Decimal | None
    evidence_grade: EvidenceStatus


@dataclass(frozen=True, slots=True, kw_only=True)
class RankedTrade:
    """One entry in a single-trade ranking output (`reports.
    find_largest_slippage_events` and its commission/spread siblings) —
    deliberately distinct from `RankedExecutionGroup`, which ranks
    *groups*, not individual trades."""

    trade_reference: str
    rank_value: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class GroupedExecutionAttribution:
    """One conditional slice of an `execution_analysis.reports`
    dependency report — mirrors `edge.reports.GroupedEdgeMetrics` /
    `probability.models.GroupedProbability` exactly, applied to
    `ExecutionQualityStats` instead."""

    group_label: str
    stats: ExecutionQualityStats


@dataclass(frozen=True, slots=True, kw_only=True)
class RankedExecutionGroup:
    """One entry in an `execution_analysis.reports` ranking output —
    the same `GroupedExecutionAttribution` plus the exact value it was
    ranked by."""

    group_label: str
    stats: ExecutionQualityStats
    rank_value: Decimal | None
