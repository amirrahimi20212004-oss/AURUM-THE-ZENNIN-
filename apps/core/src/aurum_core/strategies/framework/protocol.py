"""`StrategyInterface` (docs/03 §6; DOC-14 §9: "The strategy is a pure
function: `(MarketView, regime, config) -> SetupCandidate | NoTrade`").

Exactly one implementation per strategy version (P-03: "separate 'live
rewrites' of strategy logic are prohibited by module structure"); no
strategy in this milestone implements this Protocol in production code —
`strategies/trend_pullback` and its siblings remain `DO NOT IMPLEMENT`
stubs (B-07 open). Only test fixtures (`tests/support/fixture_strategies.py`)
implement it, to exercise the pipeline/backtest code path end-to-end.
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
