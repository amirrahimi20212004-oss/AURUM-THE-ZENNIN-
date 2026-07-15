"""Deterministic per-trade execution-cost attribution (Milestone 19
"execution_costs.py"). Every function is a pure `Decimal` reduction
over one already-supplied `TradeExecutionRecord` — no fitting, no
simulation, no randomness, no database access.

**Gross vs. net, precisely** (mirrors `paper.ledger`'s own "gross
realised P&L, before commission... never netted" convention exactly):
`net_r` is the ground-truth realised R-multiple a caller supplies,
already net of every cost the source execution engine actually applied
(`research.execution.ExecutionSimulator._finish`: `r_multiple =
(raw_pnl - commission) / risk_per_unit` — spread/slippage are already
baked into `raw_pnl` via the fill price itself, `docs/11` §5: "Spread:
charged once per round-trip trade, applied as a worse entry fill").
`gross_r` is therefore `net_r` plus back only the commission and
financing components specifically — never spread/slippage, which this
platform's own execution model has no separate ledger line for; they
are inseparable from the realised fill price itself.

**Missing-cost handling ("never fabricate values")**: a `None` cost
component contributes **zero** to `gross_r`/`total_execution_cost_r` —
this is a disclosed, deliberate treatment (an unrecorded cost is
treated as a known, honestly-absent fact, e.g. a `docs/11` §5
frictionless diagnostic run), not a guess at its true magnitude. The
field itself always remains `None` in the output (never silently
coerced to a fabricated `Decimal("0")`), so a reader can always
distinguish "zero cost" from "unknown cost" by checking the field
directly rather than trusting the aggregate alone.
"""

from __future__ import annotations

from decimal import Decimal

from aurum_core.execution_analysis.models import (
    ExecutionAttribution,
    TradeExecutionRecord,
)


def compute_expected_edge_r(record: TradeExecutionRecord) -> Decimal | None:
    """`(expected_exit - expected_entry) / risk_per_unit`, signed by
    direction (mirrors `TradeResult`'s own `raw_pnl` sign convention) —
    the R-multiple the trade would have achieved at exactly its planned
    prices, with zero cost. `None` unless `expected_entry`,
    `expected_exit`, and `risk_per_unit` are all supplied — never a
    partial guess from two of the three."""
    if (
        record.expected_entry is None
        or record.expected_exit is None
        or record.risk_per_unit is None
    ):
        return None
    raw = (
        record.expected_exit - record.expected_entry
        if record.direction == "long"
        else record.expected_entry - record.expected_exit
    )
    return raw / record.risk_per_unit


def compute_gross_r(record: TradeExecutionRecord) -> Decimal:
    """`net_r + commission_cost_r + financing_cost_r` (missing
    components contribute zero — module docstring's "Missing-cost
    handling"). Always computable: `net_r` is `TradeExecutionRecord`'s
    one mandatory outcome field."""
    commission = record.commission_cost_r or Decimal(0)
    financing = record.financing_cost_r or Decimal(0)
    return record.net_r + commission + financing


def compute_total_execution_cost_r(record: TradeExecutionRecord) -> Decimal | None:
    """Sum of every *known* cost component (`spread_cost_r`,
    `slippage_cost_r`, `commission_cost_r`, `financing_cost_r`) — `None`
    only when none at all is known (nothing to sum), never a fabricated
    zero standing in for total ignorance."""
    known = [
        c
        for c in (
            record.spread_cost_r,
            record.slippage_cost_r,
            record.commission_cost_r,
            record.financing_cost_r,
        )
        if c is not None
    ]
    if not known:
        return None
    return sum(known, Decimal(0))


def compute_execution_efficiency_pct(
    *, net_r: Decimal, expected_edge_r: Decimal | None
) -> Decimal | None:
    """`(net_r / expected_edge_r) * 100` — "what fraction of the
    theoretically perfect, zero-cost trade did we actually capture,"
    the full picture including price-side (timing/gap) effects as well
    as cost drag. `None` without a computable `expected_edge_r`, or
    when it is exactly zero (nothing to divide by)."""
    if expected_edge_r is None or expected_edge_r == 0:
        return None
    return (net_r / expected_edge_r) * Decimal(100)


def compute_edge_retained_pct(*, net_r: Decimal, gross_r: Decimal) -> Decimal | None:
    """`(net_r / gross_r) * 100` — "what fraction of the *actually
    achieved* (gross) edge survived commission/financing specifically,"
    deliberately narrower than `execution_efficiency_pct` (which also
    reflects price-side/timing effects `gross_r` already absorbed —
    see module docstring). `None` when `gross_r` is exactly zero."""
    if gross_r == 0:
        return None
    return (net_r / gross_r) * Decimal(100)


def compute_execution_attribution(record: TradeExecutionRecord) -> ExecutionAttribution:
    """Assembles every field the task brief names into one
    `ExecutionAttribution` — the module's single entry point."""
    expected_edge_r = compute_expected_edge_r(record)
    gross_r = compute_gross_r(record)
    return ExecutionAttribution(
        trade_reference=record.trade_reference,
        expected_entry=record.expected_entry,
        actual_entry=record.actual_entry,
        expected_exit=record.expected_exit,
        actual_exit=record.actual_exit,
        expected_edge_r=expected_edge_r,
        gross_r=gross_r,
        net_r=record.net_r,
        spread_cost_r=record.spread_cost_r,
        slippage_cost_r=record.slippage_cost_r,
        commission_cost_r=record.commission_cost_r,
        financing_cost_r=record.financing_cost_r,
        total_execution_cost_r=compute_total_execution_cost_r(record),
        execution_efficiency_pct=compute_execution_efficiency_pct(
            net_r=record.net_r, expected_edge_r=expected_edge_r
        ),
        edge_retained_pct=compute_edge_retained_pct(
            net_r=record.net_r, gross_r=gross_r
        ),
    )
