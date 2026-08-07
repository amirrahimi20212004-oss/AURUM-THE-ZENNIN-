"""The data-depth readiness gate (task requirement 6: "the runner must
support daily execution. The system should automatically rerun
validation once sufficient new data exists... No human intervention
should be required.").

**Honest mechanism, not a live-triggered one.** This is a cheap,
pre-flight check `run_campaign` (or its caller, the CLI) calls before
attempting the real pipeline -- it does not itself watch for data to
arrive. "Automatic, no human intervention" is delivered by *(daily
cadence, e.g. cron)* + *(this check skipping, not failing, until its
threshold is met)*: a campaign that is not yet ready today naturally
becomes ready on whichever future day the real data catches up, with no
code change and no operator action, the next time the same command
runs. Aurum has no live daemon/deployment infrastructure yet (Phase C
is still future) -- inventing one here would be well beyond this
initiative's own "orchestration infrastructure only" scope.

The one concrete criterion this module checks is `intelligence.engine`'s
own already-registered `ema_close_1h` warm-up requirement (`EMA_PERIOD *
EMA_BURN_IN_MULTIPLE` 1h candles, `FP-0003`) -- the exact real,
already-approved threshold Milestone 68 found EUR/USD structurally could
not clear yet, not a new number invented here.
"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select

from aurum_core.intelligence import (
    EMA_BURN_IN_MULTIPLE,
    EMA_PERIOD_PARAMETER_ID,
    EMA_PERIOD_PARAMETER_VERSION,
    bootstrap_feature_registry,
)
from aurum_core.marketdata.db import session_scope as marketdata_session_scope
from aurum_core.marketdata.models import Candle
from aurum_core.registry import get_parameter_value


@dataclass(frozen=True, slots=True, kw_only=True)
class ReadinessResult:
    ready: bool
    instrument: str
    timeframe: str
    required_candle_count: int
    available_candle_count: int

    @property
    def shortfall(self) -> str:
        return f"{self.available_candle_count}/{self.required_candle_count}"


def required_warmup_candle_count() -> int:
    """`ema_close_1h`'s real, currently-registered warm-up requirement
    (`intelligence.engine`'s own `EMA_PERIOD_PARAMETER_ID * EMA_BURN_
    IN_MULTIPLE`) -- reads the live registry value via `get_parameter_
    value`, the same call `FeatureEngine.evaluate` itself makes
    internally, rather than re-deriving or hardcoding a duplicate
    number. `bootstrap_feature_registry()` is idempotent (safe to call
    every process start, docs/02 P-06) and ensures the parameter exists
    to read even on a process that has never run `FeatureEngine` yet."""
    bootstrap_feature_registry()
    ema_period = int(
        get_parameter_value(
            parameter_id=EMA_PERIOD_PARAMETER_ID, version=EMA_PERIOD_PARAMETER_VERSION
        ).to_decimal()
    )
    return ema_period * EMA_BURN_IN_MULTIPLE


def check_warmup_readiness(
    *, instrument: str, timeframe: str, window_start: datetime
) -> ReadinessResult:
    """Ready when at least `required_warmup_candle_count()` real
    (`is_synthetic=False`) `timeframe` candles exist with `close_time <=
    window_start` -- i.e. before the campaign's own evaluation window
    even begins, mirroring `FeatureEngine`'s own backward-looking `1h`
    lookback. This is a cheap depth proxy, not a substitute for
    `FeatureEngine`'s own precise per-evaluation-instant `WARMUP` check
    -- its purpose is to avoid running the full, expensive pipeline for
    a campaign structurally guaranteed to produce nothing but
    `uncertain` (Milestone 68's own empirical finding for EUR/USD at
    this exact threshold)."""
    required = required_warmup_candle_count()
    with marketdata_session_scope() as session:
        available = session.execute(
            select(func.count())
            .select_from(Candle)
            .where(
                Candle.instrument == instrument,
                Candle.timeframe == timeframe,
                Candle.close_time <= window_start,
                Candle.is_synthetic.is_(False),
            )
        ).scalar_one()
    return ReadinessResult(
        ready=available >= required,
        instrument=instrument,
        timeframe=timeframe,
        required_candle_count=required,
        available_candle_count=available,
    )
