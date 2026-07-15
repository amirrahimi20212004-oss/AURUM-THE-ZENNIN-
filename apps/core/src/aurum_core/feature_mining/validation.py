"""Automatic per-computation validation (Milestone 21 task brief
"Feature Validation") — every check the brief names, run centrally by
`engine.py` before any feature's own `compute` callable runs, so no
individual feature re-implements timestamp/warmup/missing-data checking
itself (DRY, and impossible to get subtly wrong five different ways
across thirty features).

**Never silently repair data** (task brief's own rule, echoing P-11/
P-14): every failure below degrades the *status* a `FeatureResult`
carries; nothing here reorders, imputes, clamps, or drops a bar to make
a computation succeed anyway.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.feature_mining.feature import (
    ALL_REQUIRED_INPUTS,
    FeatureComputationContext,
    FeatureStatus,
)
from aurum_core.feature_mining.registry import Feature


@dataclass(frozen=True, slots=True, kw_only=True)
class PreflightResult:
    status: FeatureStatus
    reasons: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return self.status == "OK"


def _validate_required_inputs(
    context: FeatureComputationContext, *, required_inputs: tuple[str, ...]
) -> tuple[str, ...]:
    unknown = [i for i in required_inputs if i not in ALL_REQUIRED_INPUTS]
    if unknown:
        raise ValueError(
            f"required_inputs entries must be a subset of {sorted(ALL_REQUIRED_INPUTS)}, "
            f"got unknown entries: {unknown}"
        )
    reasons: list[str] = []
    if "volume" in required_inputs and any(bar.volume is None for bar in context.bars):
        reasons.append("volume is required but missing on at least one bar")
    if "spread" in required_inputs and any(bar.spread is None for bar in context.bars):
        reasons.append("spread is required but missing on at least one bar")
    if "session_open" in required_inputs and context.session_open is None:
        reasons.append("session_open is required but not supplied on the context")
    if "session_close" in required_inputs and context.session_close is None:
        reasons.append("session_close is required but not supplied on the context")
    return tuple(reasons)


def _validate_finite(context: FeatureComputationContext) -> tuple[str, ...]:
    """Redundant defense-in-depth: `MarketBar.__post_init__` already
    refuses non-finite (`NaN`/`Infinity`) OHLCV values at construction
    time, so this should never actually trigger through this module's
    own public API — checked here anyway, directly, since the task
    brief names it as its own explicit validation concern."""
    reasons: list[str] = []
    for bar in context.bars:
        for name, value in (
            ("open", bar.open),
            ("high", bar.high),
            ("low", bar.low),
            ("close", bar.close),
            ("volume", bar.volume),
            ("spread", bar.spread),
        ):
            if value is not None and not value.is_finite():
                reasons.append(
                    f"bar at {bar.timestamp.isoformat()} has non-finite {name}"
                )
    return tuple(reasons)


def _validate_timestamp_alignment(
    context: FeatureComputationContext,
) -> tuple[str, ...]:
    """Bars must be in strictly increasing chronological order — never
    re-sorted here (never silently repair data)."""
    reasons: list[str] = []
    previous = None
    for bar in context.bars:
        if previous is not None and bar.timestamp <= previous:
            reasons.append(
                f"bars are not strictly increasing: {bar.timestamp.isoformat()} does "
                f"not follow {previous.isoformat()}"
            )
        previous = bar.timestamp
    return tuple(reasons)


def _validate_no_lookahead(context: FeatureComputationContext) -> tuple[str, ...]:
    """No bar may carry a timestamp after `evaluation_time` (P-02)."""
    return tuple(
        f"bar at {bar.timestamp.isoformat()} is after evaluation_time "
        f"{context.evaluation_time.isoformat()}"
        for bar in context.bars
        if bar.timestamp > context.evaluation_time
    )


def run_preflight(
    context: FeatureComputationContext,
    *,
    warmup_length: int,
    required_inputs: tuple[str, ...],
) -> PreflightResult:
    """The single entry point `engine.py` calls before invoking any
    feature's own `compute`. Checks run in a fixed order, each capable of
    short-circuiting to its own status — a look-ahead breach is checked
    first (P-02 is never subordinate to a mere data-completeness
    concern), then structural corruption, then completeness/warmup."""
    lookahead_reasons = _validate_no_lookahead(context)
    if lookahead_reasons:
        return PreflightResult(status="LOOKAHEAD_VIOLATION", reasons=lookahead_reasons)

    alignment_reasons = _validate_timestamp_alignment(context)
    finite_reasons = _validate_finite(context)
    corrupt_reasons = alignment_reasons + finite_reasons
    if corrupt_reasons:
        return PreflightResult(status="CORRUPT", reasons=corrupt_reasons)

    if len(context.bars) < warmup_length:
        return PreflightResult(
            status="WARMUP",
            reasons=(
                f"{len(context.bars)} bars supplied, {warmup_length} required for warmup",
            ),
        )

    missing_reasons = _validate_required_inputs(
        context, required_inputs=required_inputs
    )
    if missing_reasons:
        return PreflightResult(status="UNAVAILABLE", reasons=missing_reasons)

    return PreflightResult(status="OK", reasons=())


def validate_output_range(
    value: Decimal | None, *, lower: Decimal | None = None, upper: Decimal | None = None
) -> bool:
    """Structural sanity only (e.g. a percentile must fall in `[0,
    100]`) — never a market-behaviour threshold (mirrors `docs/18`
    §7's own "structural sanity, not market thresholds" distinction).
    `None` always passes (nothing to range-check)."""
    if value is None:
        return True
    if lower is not None and value < lower:
        return False
    return upper is None or value <= upper


def verify_reproducibility(
    feature: Feature, context: FeatureComputationContext
) -> bool:
    """Computes `feature` over `context` twice and compares the raw
    outcome for exact equality — the direct, executable proof behind
    `FeatureMetadata.deterministic`/`FeatureResult.quality.
    reproducibility`, rather than an assumption."""
    first = feature.compute(context)
    second = feature.compute(context)
    return first == second
