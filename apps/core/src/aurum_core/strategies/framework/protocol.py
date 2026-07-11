"""`StrategyInterface` (docs/03 §6; DOC-14 §9: "The strategy is a pure
function: `(MarketView, regime, config) -> SetupCandidate | NoTrade`").

Exactly one implementation per strategy version (P-03: "separate 'live
rewrites' of strategy logic are prohibited by module structure").
Milestone 5 gives this Protocol its first real, production
implementation — `strategies.trend_pullback.TrendPullbackStrategy` — as
an explicitly **research-only** hypothesis (docs/14 §16 remains
unsigned, B-07 remains open; see that module's docstring). Its three
siblings (`failed_breakout`, `opening_drive`, `range_reversion`) remain
`DO NOT IMPLEMENT` stubs — registered in `registry.strategy_registrations`
as `implementation_status="not_implemented"` so the Strategy Registry
can report their absence honestly, never a fake pass. Test fixtures
(`tests/support/fixture_strategies.py`) also implement this Protocol,
independently of any real strategy, to exercise the pipeline/backtest
code path end-to-end without depending on trading logic being real.
"""

from typing import Protocol

from aurum_core.strategies.framework.context import StrategyContext
from aurum_core.strategies.framework.outputs import NoTrade, SetupCandidate


class StrategyInterface(Protocol):
    """`strategy_id`/`strategy_version` are readable identity attributes
    (declared as `@property` so frozen-dataclass implementations satisfy
    this Protocol — see `strategies.framework.types`'s module docstring
    for why) so a caller can log/persist them without first invoking
    `evaluate()` — mirrors how every other Aurum versioned artifact
    exposes its own identity."""

    @property
    def strategy_id(self) -> str: ...
    @property
    def strategy_version(self) -> str: ...

    def evaluate(self, context: StrategyContext) -> SetupCandidate | NoTrade: ...
