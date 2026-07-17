"""Concentration limits (`docs/42` §4/§8, PIE-03) -- the
Herfindahl-Hirschman Index over allocation weights, checked against
`PortfolioParameters.max_portfolio_concentration_hhi` (PF-02).
**Reported, never enforced** -- no portfolio veto exists this milestone
(PIE-11 excluded, `docs/41` §11). Under a realistic Version-1 universe
(at most one active, championed strategy -- `docs/01` §3.4, B-07 open),
the index is always exactly 1.0 and therefore always above PF-02's
research-default 0.6 ceiling; this is the honest, disclosed consequence
of B-15, not a bug (`docs/42` §8).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class ConcentrationReport:
    herfindahl_index: Decimal
    ceiling: Decimal
    breached: bool
    weights_by_strategy: dict[str, Decimal]


def compute_concentration(
    weights_by_strategy: Mapping[str, Decimal], *, ceiling: Decimal
) -> ConcentrationReport:
    """`docs/42` §8. `weights_by_strategy` must already sum to 1 (as
    `portfolio.budgeting.compute_inverse_volatility_weights` guarantees)
    -- this function does not itself normalise, so a caller-supplied,
    non-normalised weight set is a caller bug, not silently corrected."""
    if not weights_by_strategy:
        raise ValueError("weights_by_strategy must be non-empty")
    hhi = sum((w * w for w in weights_by_strategy.values()), Decimal(0))
    return ConcentrationReport(
        herfindahl_index=hhi,
        ceiling=ceiling,
        breached=hhi > ceiling,
        weights_by_strategy=dict(weights_by_strategy),
    )
