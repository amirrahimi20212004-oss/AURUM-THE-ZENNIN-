"""Temporal features (Milestone 21 task brief "Initial Feature Library /
Temporal"): Session Position, Time Since Session Open, Time Until
Session Close, Daily Position, Weekly Position, Monthly Position — six
features, exactly as named.

**Session boundaries are explicitly caller-supplied, never derived**
(P-11's "no fabricated market data" discipline, applied here to
calendar facts): this module has no import path to `intelligence.
sessions`/`docs/07`'s own session-definition logic (a deliberate leaf
boundary, `docs/35` §import-boundary) — a caller who knows the
applicable session's open/close passes them on `FeatureComputationContext`;
the three Session-scoped features below report `UNAVAILABLE` honestly
when they are absent, never guessing a session boundary this module
was never told. Daily/Weekly/Monthly Position, by contrast, are always
computable from `evaluation_time` alone (plain UTC calendar arithmetic,
ISO week starting Monday 00:00 UTC), needing no external input."""

from __future__ import annotations

from calendar import monthrange
from datetime import timedelta
from decimal import Decimal

from aurum_core.feature_mining.categories import FeatureCategory
from aurum_core.feature_mining.feature import (
    FeatureComputationContext,
    RawFeatureOutcome,
)
from aurum_core.feature_mining.metadata import build_feature_metadata
from aurum_core.feature_mining.registry import Feature, register_feature

_CATEGORY: FeatureCategory = "temporal"
_SECONDS_PER_DAY = Decimal(86400)


def compute_session_position(context: FeatureComputationContext) -> RawFeatureOutcome:
    if context.session_open is None or context.session_close is None:
        return (None, "UNAVAILABLE", ("session_open/session_close not supplied",))
    total = Decimal(str((context.session_close - context.session_open).total_seconds()))
    if total == 0:
        return (None, "UNAVAILABLE", ("session_open equals session_close",))
    elapsed = Decimal(
        str((context.evaluation_time - context.session_open).total_seconds())
    )
    return (elapsed / total, "OK", ())


def compute_time_since_session_open(
    context: FeatureComputationContext,
) -> RawFeatureOutcome:
    if context.session_open is None:
        return (None, "UNAVAILABLE", ("session_open not supplied",))
    elapsed = Decimal(
        str((context.evaluation_time - context.session_open).total_seconds())
    )
    return (elapsed, "OK", ())


def compute_time_until_session_close(
    context: FeatureComputationContext,
) -> RawFeatureOutcome:
    if context.session_close is None:
        return (None, "UNAVAILABLE", ("session_close not supplied",))
    remaining = Decimal(
        str((context.session_close - context.evaluation_time).total_seconds())
    )
    return (remaining, "OK", ())


def compute_daily_position(context: FeatureComputationContext) -> RawFeatureOutcome:
    evaluation_time = context.evaluation_time
    day_start = evaluation_time.replace(hour=0, minute=0, second=0, microsecond=0)
    elapsed = Decimal(str((evaluation_time - day_start).total_seconds()))
    return (elapsed / _SECONDS_PER_DAY, "OK", ())


def compute_weekly_position(context: FeatureComputationContext) -> RawFeatureOutcome:
    evaluation_time = context.evaluation_time
    day_start = evaluation_time.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = day_start - timedelta(days=evaluation_time.isoweekday() - 1)
    elapsed = Decimal(str((evaluation_time - week_start).total_seconds()))
    return (elapsed / (_SECONDS_PER_DAY * Decimal(7)), "OK", ())


def compute_monthly_position(context: FeatureComputationContext) -> RawFeatureOutcome:
    evaluation_time = context.evaluation_time
    day_start = evaluation_time.replace(hour=0, minute=0, second=0, microsecond=0)
    month_start = day_start.replace(day=1)
    days_in_month = monthrange(evaluation_time.year, evaluation_time.month)[1]
    elapsed = Decimal(str((evaluation_time - month_start).total_seconds()))
    return (elapsed / (_SECONDS_PER_DAY * Decimal(days_in_month)), "OK", ())


def _register_v1() -> None:
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-TEMP-001",
                version="v1",
                category=_CATEGORY,
                description=(
                    "Session Position: (evaluation_time - session_open) / "
                    "(session_close - session_open), fraction of the caller-supplied "
                    "session elapsed."
                ),
                warmup_length=1,
                required_inputs=("session_open", "session_close"),
            ),
            compute=compute_session_position,
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-TEMP-002",
                version="v1",
                category=_CATEGORY,
                description=(
                    "Time Since Session Open: seconds elapsed since the caller-supplied "
                    "session_open."
                ),
                warmup_length=1,
                required_inputs=("session_open",),
            ),
            compute=compute_time_since_session_open,
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-TEMP-003",
                version="v1",
                category=_CATEGORY,
                description=(
                    "Time Until Session Close: seconds remaining until the "
                    "caller-supplied session_close."
                ),
                warmup_length=1,
                required_inputs=("session_close",),
            ),
            compute=compute_time_until_session_close,
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-TEMP-004",
                version="v1",
                category=_CATEGORY,
                description=(
                    "Daily Position: fraction of the UTC calendar day elapsed at "
                    "evaluation_time."
                ),
                warmup_length=1,
                required_inputs=(),
            ),
            compute=compute_daily_position,
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-TEMP-005",
                version="v1",
                category=_CATEGORY,
                description=(
                    "Weekly Position: fraction of the ISO week (Monday 00:00 UTC "
                    "start) elapsed at evaluation_time."
                ),
                warmup_length=1,
                required_inputs=(),
            ),
            compute=compute_weekly_position,
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-TEMP-006",
                version="v1",
                category=_CATEGORY,
                description=(
                    "Monthly Position: fraction of the UTC calendar month elapsed at "
                    "evaluation_time."
                ),
                warmup_length=1,
                required_inputs=(),
            ),
            compute=compute_monthly_position,
        )
    )


_register_v1()
