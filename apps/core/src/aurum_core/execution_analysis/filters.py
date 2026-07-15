"""Conditioning dimensions (Milestone 19 `reports.py`'s own list:
Strategy, Regime, Session, Weekday, Instrument, Confidence Bucket, Risk
Profile, Time Window). Every function partitions a flat
`TradeExecutionRecord` list into labelled groups — mirrors
`probability.filters`' own grouping-key conventions exactly (same
"unknown" fallback, same equal-width confidence-bucket boundaries, same
resolver-based Risk Profile), applied to `TradeExecutionRecord` instead
of `EdgeObservation`, for the identical reason `probability.filters`
could not reuse `edge.reports`' own grouping helper: this module needs
the raw member records per group, not an already-reduced statistic.

**Weekday/Time Window are derived from `entry_time`**, never stored as
separate fields on `TradeExecutionRecord` — the identical "derived,
never caller-supplied, so it can never contradict its own timestamp"
discipline `edge.observations` already applies to `day_of_week`/
`time_of_day_seconds`.
"""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal

from aurum_core.execution_analysis.models import TradeExecutionRecord

DEFAULT_CONFIDENCE_BUCKET_COUNT = 10
DEFAULT_TIME_WINDOW_COUNT = 24
"""Identical defaults to `probability.calibration.DEFAULT_BUCKET_COUNT`
/ `probability.filters.DEFAULT_TIME_WINDOW_COUNT` — kept as separate
module-level constants (not imported from `probability`, which this
module has no import path to) since both are simply the standard
10-bucket/24-hour conventions already established platform-wide."""

_SECONDS_PER_DAY = 86400


def _group(
    records: list[TradeExecutionRecord], key_fn: Callable[[TradeExecutionRecord], str]
) -> dict[str, list[TradeExecutionRecord]]:
    groups: dict[str, list[TradeExecutionRecord]] = {}
    for r in records:
        groups.setdefault(key_fn(r), []).append(r)
    return groups


def day_of_week(record: TradeExecutionRecord) -> int:
    """ISO weekday of `entry_time`, UTC: 1=Monday ... 7=Sunday — the
    identical derivation `edge.observations` uses."""
    return record.entry_time.isoweekday()


def time_of_day_seconds(record: TradeExecutionRecord) -> int:
    """Seconds since UTC midnight on `entry_time`'s own date — the
    identical derivation `edge.observations` uses."""
    t = record.entry_time
    return t.hour * 3600 + t.minute * 60 + t.second


def group_by_strategy(
    records: list[TradeExecutionRecord],
) -> dict[str, list[TradeExecutionRecord]]:
    return _group(records, lambda r: r.strategy_id)


def group_by_regime(
    records: list[TradeExecutionRecord],
) -> dict[str, list[TradeExecutionRecord]]:
    return _group(records, lambda r: r.market_regime or "unknown")


def group_by_session(
    records: list[TradeExecutionRecord],
) -> dict[str, list[TradeExecutionRecord]]:
    return _group(records, lambda r: r.session or "unknown")


def group_by_weekday(
    records: list[TradeExecutionRecord],
) -> dict[str, list[TradeExecutionRecord]]:
    return _group(records, lambda r: str(day_of_week(r)))


def group_by_instrument(
    records: list[TradeExecutionRecord],
) -> dict[str, list[TradeExecutionRecord]]:
    """`"unknown"` fallback — this platform is single-instrument
    (XAU/USD) in v1 (`docs/01` §3.1); `TradeExecutionRecord.instrument`
    is optional precisely because most sources do not (yet) supply one,
    an honest, disclosed gap, never a fabricated constant."""
    return _group(records, lambda r: r.instrument or "unknown")


def group_by_confidence_bucket(
    records: list[TradeExecutionRecord],
    *,
    bucket_count: int = DEFAULT_CONFIDENCE_BUCKET_COUNT,
) -> dict[str, list[TradeExecutionRecord]]:
    if bucket_count < 1:
        raise ValueError("bucket_count must be >= 1")
    width = Decimal(1) / Decimal(bucket_count)

    def _label(r: TradeExecutionRecord) -> str:
        if r.expected_probability is None:
            return "unknown"
        index = int(r.expected_probability / width)
        if index >= bucket_count:
            index = bucket_count - 1
        return str(width * Decimal(index))

    return _group(records, _label)


def group_by_time_window(
    records: list[TradeExecutionRecord],
    *,
    window_count: int = DEFAULT_TIME_WINDOW_COUNT,
) -> dict[str, list[TradeExecutionRecord]]:
    """Equal-width bucket of `time_of_day_seconds` — plain integer
    floor division throughout (`width = 86400 // window_count`), never
    `float` (ADR-0003/ADR-0010), mirroring `probability.filters.
    group_by_time_window` exactly."""
    if window_count < 1:
        raise ValueError("window_count must be >= 1")
    width = _SECONDS_PER_DAY // window_count

    def _label(r: TradeExecutionRecord) -> str:
        index = time_of_day_seconds(r) // width
        if index >= window_count:
            index = window_count - 1
        if window_count == DEFAULT_TIME_WINDOW_COUNT:
            return f"{index:02d}"
        return str(index)

    return _group(records, _label)


def group_by_risk_profile(
    records: list[TradeExecutionRecord],
    *,
    risk_profile_of: Callable[[TradeExecutionRecord], str | None] | None = None,
) -> dict[str, list[TradeExecutionRecord]]:
    """ "Risk Profile" — identical honesty note to `probability.filters.
    group_by_risk_profile`: no field anywhere in this platform's
    already-persisted trade records identifies which `risk.profile.
    RiskProfile` was in effect. Without a caller-supplied resolver,
    every record groups under `"unknown"`."""
    resolver = risk_profile_of or (lambda _r: None)
    return _group(records, lambda r: resolver(r) or "unknown")
