"""`StrategyContext` — the single, explicit, immutable input every
strategy's `evaluate()` receives (task scope item 2: "Inputs must be
explicit, immutable context"). Constructed by `pipeline` (live) or
`research.backtest` (replay) — never by `strategies` code itself, which
has no storage-client access at all (docs/03 §3: "No storage clients;
consumes MarketView only").
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from aurum_contracts import DecimalValue, RegimeRecord

from aurum_core.common.time import require_utc
from aurum_core.strategies.framework.types import FeatureViewLike, MarketViewLike


@dataclass(frozen=True, slots=True, kw_only=True)
class StrategyContext:
    """`regime_record` is `None` only if no classification has ever been
    produced for `instrument` at or before `evaluation_time` (a genuinely
    "never classified yet" state, distinct from a `RegimeRecord` whose
    `regime` happens to be `"uncertain"` — the latter is B-06's honest
    current output, DOC-17/`intelligence.RegimeEngine`, still a real
    record). `parameters` is the resolved `FP-xx` -> value mapping this
    strategy's config version pins (ADR-0012) — a strategy never reads a
    registry parameter directly, only through this already-resolved
    mapping.
    """

    instrument: str
    evaluation_time: datetime
    market_view: MarketViewLike
    feature_view: FeatureViewLike
    regime_record: RegimeRecord | None
    config_version: str
    parameters: Mapping[str, DecimalValue]

    def __post_init__(self) -> None:
        if not self.instrument.strip():
            raise ValueError("instrument must be a non-empty string")
        require_utc(self.evaluation_time, field_name="evaluation_time")
        if not self.config_version.strip():
            raise ValueError("config_version must be a non-empty string")
