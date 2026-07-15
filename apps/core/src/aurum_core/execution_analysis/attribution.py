"""Complete trade decomposition (Milestone 19 "attribution.py"). Every
completed trade is explainable as one telescoping waterfall:

```
Expected Edge
  - Spread
  - Slippage
  - Commission
  - Financing
  - Timing            <- disclosed residual, see below
= Net Realised Edge
```

**"Nothing may be hidden."** `spread_r`/`slippage_r`/`commission_r`/
`financing_r` always carry a real `Decimal` (a missing cost component
contributes zero, the identical policy `execution_costs.
compute_gross_r` already uses — never a fabricated non-zero guess).
`timing_r` is the one honestly-nullable step: it is defined as
*whatever value makes the waterfall telescope exactly* —

```
timing_r = expected_edge_r - spread_r - slippage_r - commission_r
           - financing_r - net_realised_edge_r
```

— so it captures every effect the four named costs do not (gap risk
between the planned and actual entry/exit beyond the named cost
components, ordering effects, anything this module has no separate
line item for) rather than silently omitting it or mis-attributing it
to one of the named costs. `timing_r` is `None` only when
`expected_edge_r` itself is unknown (no planned-price anchor was
supplied) — in that case there is nothing to reconcile against, and
this module says so honestly instead of guessing.

By construction, whenever `timing_r` is not `None`:
`expected_edge_r - spread_r - slippage_r - commission_r - financing_r
- timing_r == net_realised_edge_r`, exactly, in exact `Decimal`
arithmetic — proven directly by `test_execution_analysis_attribution.py`.
"""

from __future__ import annotations

from decimal import Decimal

from aurum_core.execution_analysis.execution_costs import compute_expected_edge_r
from aurum_core.execution_analysis.models import (
    AttributionWaterfall,
    TradeExecutionRecord,
)


def decompose_trade(record: TradeExecutionRecord) -> AttributionWaterfall:
    """Assembles the full six-step waterfall for one trade."""
    expected_edge_r = compute_expected_edge_r(record)
    spread_r = record.spread_cost_r or Decimal(0)
    slippage_r = record.slippage_cost_r or Decimal(0)
    commission_r = record.commission_cost_r or Decimal(0)
    financing_r = record.financing_cost_r or Decimal(0)

    timing_r: Decimal | None = None
    if expected_edge_r is not None:
        timing_r = (
            expected_edge_r
            - spread_r
            - slippage_r
            - commission_r
            - financing_r
            - record.net_r
        )

    return AttributionWaterfall(
        trade_reference=record.trade_reference,
        expected_edge_r=expected_edge_r,
        spread_r=spread_r,
        slippage_r=slippage_r,
        commission_r=commission_r,
        financing_r=financing_r,
        timing_r=timing_r,
        net_realised_edge_r=record.net_r,
    )


def decompose_trades(
    records: list[TradeExecutionRecord],
) -> tuple[AttributionWaterfall, ...]:
    """`decompose_trade` applied to a whole batch, in the same order —
    the one function `attribution` reports/aggregations call, never a
    caller re-implementing the per-trade loop themselves."""
    return tuple(decompose_trade(r) for r in records)
